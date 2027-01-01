"""Add annotated hazard scenes and fit mirror-averaged, class-balanced CPU heads."""
import base64
import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score

from build_encoder import build, SHA
from expand_scenes import extend, training_archive
from fetch import fetch
import fetch_india
import india_images as data
from prepare import dhash

# Class IDs from archive YAML. Ignore unlabelled and improperly closed covers.
SOURCES = [
    ("saurabhshahane/roadway-flooding-image-dataset", "f093328d9b607c409eb66eb071727d46be697ebb574d2b2f19407d5801a95003", None),
    ("cubeai/manhole-for-yolov8", "9e083e9cd3ee3c4ca64cfa8fc37079058bba87696424a033dbafca1bdbc7ca7f", "1"),
    ("amandapriyashantha/manhole-detection-dataset", "ab04fc78775936a3028868acd68271910b757a45651606d89d5d504b8b8762d8", "2"),
    ("deeppratap/manhole-detection", "7f145af3f6a7825ce62a5023f341f02312d39f128b11d525ddd7c67194d27cbf", "1"),
]


def add_hazards(rows):
    known = {r["sha256"] for r in rows}
    hashes = []
    for key in sorted(known):
        with Image.open(data.CACHE / (key+".png")) as im:
            hashes.append(dhash(im))
    audit = {}
    for source, sha, code in SOURCES:
        target = data.DATA / (source.split("/")[0] + ".zip")
        fetch("https://api.kaggle.com/v1/datasets/download/"+source, target, {target.name:sha})
        counts = Counter()
        audit[source] = counts
        with zipfile.ZipFile(target) as z:
            for p in sorted(z.namelist(),key=lambda s:hashlib.sha256(s.encode()).digest()):
                if "/images/" not in p or not p.lower().endswith((".jpg",".png",".jpeg")):
                    continue
                counts["scanned"] += 1
                label_path = p.replace("/images/","/labels/").rsplit(".",1)[0]+".txt"
                if code is None:
                    mask_path = "Dataset/labels/label_" + Path(p).stem.split("_")[-1] + ".png"
                    with Image.open(io.BytesIO(z.read(mask_path))) as mask:
                        low,high=mask.convert("L").getextrema()
                    if low==high:
                        counts["empty_mask"] += 1
                        continue
                    labels={"flood"}
                elif label_path in z.namelist():
                    labels = {line.split()[0] for line in z.read(label_path).decode("utf-8-sig").splitlines() if line.strip()}
                else:
                    counts["missing"] += 1
                    continue
                if code is None:
                    label = "waterlogging"
                elif code in labels:
                    label = "open_drain"
                elif code and labels == {"0"} and counts["other"] < 100:
                    label = "other"
                else:
                    counts["skipped"] += 1
                    continue
                raw = z.read(p)
                key = hashlib.sha256(raw).hexdigest()
                if key in known:
                    counts["exact"] += 1
                    continue
                known.add(key)
                try:
                    with Image.open(io.BytesIO(raw)) as src:
                        src.draft("RGB",(448,448))
                        im = ImageOps.exif_transpose(src).convert("RGB").resize((224,224), Image.Resampling.BILINEAR)
                except OSError:
                    counts["invalid"] += 1
                    continue
                a,b = dhash(im),dhash(ImageOps.mirror(im))
                if any(min((h^a).bit_count(), (h^b).bit_count())<=6 for h in hashes):
                    counts["similar"] += 1
                    continue
                hashes.append(a)
                im.save(data.CACHE/(key+".png"))
                rows.append(dict(sha256=key,label=label,split="train",source=source))
                counts[label] += 1
        print("SOURCE_AUDIT",source,dict(counts),flush=True)
    return audit


def main():
    build("civic-encoder.onnx")
    fetch_india.main()
    data.build(shared_scenes=True)
    with data.MANIFEST.open() as stream:
        rows = list(csv.DictReader(stream))
    waste = "garbage-object-detection"
    extend(rows, waste, ("valid", "test"), "garbage")
    extend(rows, "pothole-segmentation", ("train", "valid", "test"), "road_damage")
    training_archive()
    extend(rows, waste, ("train",), "garbage", 2000)
    old = len(rows)
    assert old == 5686
    audit = add_hazards(rows)
    if not audit[SOURCES[0][0]]["waterlogging"] or not sum(c["open_drain"] for c in audit.values()):
        raise ValueError("Both target categories must have new data")
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=1
    session=ort.InferenceSession("civic-encoder.onnx",opts,providers=["CPUExecutionProvider"])
    def feature(im):
        rgb=np.asarray(im,dtype=np.float32)/255
        x=((rgb-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype("float32")
        return (session.run(None,{"x":x})[0][0]+session.run(None,{"x":x[:,:,:,::-1].copy()})[0][0])/2
    from concurrent.futures import ThreadPoolExecutor
    def read_feature(row):
        with Image.open(data.CACHE/(row["sha256"]+".png")) as im:
            return feature(im)
    with ThreadPoolExecutor(3) as pool:
        x=np.array(list(pool.map(read_feature,rows)))
    split=np.array([r["split"] for r in rows])
    labels=np.array([r["label"] for r in rows])
    val,test = split=="validation",split=="test"
    results=dict(sources=audit,total=len(rows),folds={s:dict(Counter(labels[split==s])) for s in set(split)})
    params=[]
    heads=["road_damage","garbage","waterlogging","open_drain"]
    for code in heads:
        y=(labels==code).astype(int)
        results[code]={}
        for variant,n in [("before",old),("expanded",len(rows))]:
            train=(split=="train") & (np.arange(len(rows))<n)
            freq=Counter(labels[train])
            ref=Counter(labels[:1238][split[:1238]=="train"])
            w=np.array([ref[k]/freq[k] for k in labels[train]])
            for value in (0,1):
                g=y[train]==value
                w[g]*=g.sum()/w[g].sum()
            clf=LogisticRegression(class_weight="balanced",max_iter=1000,C=.1)
            clf.fit(x[train],y[train],sample_weight=w)
            weights=np.r_[clf.coef_[0],clf.intercept_].astype("<f4")
            prob=1/(1+np.exp(-np.clip(x@weights[:-1]+weights[-1],-40,40)))
            t=max([i/100 for i in range(35,96,5)],key=lambda a:(f1_score(y[val],prob[val]>=a),a))
            stats=classification_report(y[test],prob[test]>=t,output_dict=True,zero_division=0)["1"]
            results[code][variant]=dict(threshold=t,**stats)
            if variant=="expanded":params.append(weights)
    packed=np.array(params,dtype="<f4").tobytes()
    results["sha256"]=hashlib.sha256(packed).hexdigest()
    print("HAZARD_METRICS",json.dumps(results))
    text=base64.b64encode(packed).decode()
    for i in range(0,len(text),900):print("HEAD_PART",i,text[i:i+900])
    bundle=dict(encoder=SHA,classes=heads,weights=text,sha256=results["sha256"],
                thresholds=[results[c]["expanded"]["threshold"] for c in heads])
    Path("hazard-heads.json").write_text(json.dumps(bundle))
    for p in sorted(Path("apps/web/public/images/auth/source").glob("*.jpg")):
        with Image.open(p) as im:
            z=feature(im.convert("RGB").resize((224,224),Image.Resampling.BILINEAR))
        print("PROBE",p.name,[round(float(1/(1+np.exp(-z@w[:-1]-w[-1]))),3) for w in params])


if __name__=="__main__":
    main()
