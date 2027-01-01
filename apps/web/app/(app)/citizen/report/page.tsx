"use client";
import {getStoredAuth} from "../../../../lib/auth";
import {SceneReview} from "../../../../components/SceneReview";
import {combine,useScene} from "../../../../lib/scene";
import {EvidenceCheck} from "../../../../components/EvidenceCheck";
import {Dictate} from "./Dictate";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle,
} from "lucide-react";
import type { Category } from "@grievancegrid/api-client";
import { getApiClient } from "../../../../lib/api";
import { ReadingContainer } from "../../../../components/Layout";
import { LocationPicker } from "../../../../components/LocationPicker";
import { PhotoUploader } from "../../../../components/PhotoUploader";

const privateInfo = /[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b(?:\d[ -]?){9,14}\d\b/gi;
function mask(value:string){return value.replace(privateInfo,"[removed]")}

const STEPS = [
  { step: 1, name: "Details" },
  { step: 2, name: "Location" },
  { step: 3, name: "Photo" },
  { step: 4, name: "Review" },
];

interface DynamicCategory {
  id: string;
  code: string;
  label: string;
  description: string;
  target_hours: number;
  icon?: string;
  photo_rule?: "required" | "recommended" | "optional";
}

export default function ReportStepperPage() {
  const router = useRouter();
  const [currentStep, setCurrentStep] = useState(1);
  const [busy, setBusy] = useState(false);
  const [categoriesList, setCategoriesList] = useState<DynamicCategory[]>([]);
  const [catalogError,setCatalogError]=useState(false);
  function loadCategories(){
    setCatalogError(false);
    getApiClient().categories().then(rows=>{
      setCategoriesList(rows);
      setCatalogError(!rows.length);
    }).catch(()=>setCatalogError(true));
  }
  useEffect(loadCategories,[]);

  // Form Fields
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const draft = mask(title + " " + description);
  const [service, setService] = useState("");
  const [override, setOverride] = useState("");
  const [match, setMatch] = useState<{draft:string; codes:Category[]; unavailable:boolean}>();
  const ready = title.trim().length >= 5 && description.trim().length >= 20;
  useEffect(() => {
    if (!ready || !categoriesList.length) return;
    let active = true;
    const timer = window.setTimeout(async () => {
      try {
        const result = await getApiClient().topics(draft);
        const codes = result.categories.filter(code => categoriesList.some(c => c.code === code));
        if (active) setMatch({draft, codes, unavailable: !result.enabled});
      } catch {
        if (active) setMatch({draft, codes: [], unavailable: true});
      }
    }, 450);
    return () => {active = false; window.clearTimeout(timer);};
  }, [ready, draft, categoriesList]);
  const result = match?.draft === draft ? match : undefined;
  const [photo,setPhoto]=useState<File|null>(null);
  const [processing,setProcessing]=useState(false);
  const scene=useScene(photo);
  const visual=scene.result?.state==="match"?scene.result.code:"";
  const photoCode=categoriesList.some(c=>c.code===visual)?visual:"";
  const codes=result&&!result.unavailable?result.codes:[];
  const combined=combine(codes,photoCode);
  const predicted=combined.code;
  const conflict=combined.mode==="conflict"&&!override;
  const category=override||predicted||(result&&categoriesList.some(c=>c.code===service)?service:"");
  const checking=processing||scene.result?.state==="pending"||(ready&&!result&&!!categoriesList.length);
  const [landmark, setLandmark] = useState("");
  const [latitude, setLatitude] = useState<number | null>(null);
  const [longitude, setLongitude] = useState<number | null>(null);
  const [accuracy, setAccuracy] = useState<number | null>(null);
  const [locationSource, setLocationSource] = useState<"manual" | "device">("manual");
  const [cannotTakeSafely, setCannotTakeSafely] = useState(false);
  const [safetyReason, setSafetyReason] = useState("");

  const [requestId,setRequestId]=useState("");
  const [remember,setRemember]=useState(false);
  const key=()=> "gg-draft-"+getStoredAuth()?.user.id;
  useEffect(()=>{
    setRequestId(crypto.randomUUID());
    const selected=new URLSearchParams(window.location.hash.slice(1)).get("service");
    if(selected && /^[a-z0-9_-]{1,32}$/i.test(selected))setService(selected);
    try{
      const raw=localStorage.getItem(key());
      if(!raw)return;
      const saved=JSON.parse(raw);
      if(!saved.requestId||Date.now()-saved.time>86400000){localStorage.removeItem(key());return}
      setRequestId(saved.requestId);
      setTitle(saved.title);setDescription(saved.description);setService("");
      setLatitude(saved.latitude);setLongitude(saved.longitude);setLocationSource(saved.locationSource);
      setLandmark(saved.landmark);setSafetyReason(saved.safetyReason);setCannotTakeSafely(saved.cannotTakeSafely);
      setRemember(true);
      toast.info("Draft restored. Reattach any photo before submitting.");
    }catch{toast.error("Your browser could not restore the saved draft.")}
  },[]);
  useEffect(()=>{
    if(!requestId || !remember)return;
    try{localStorage.setItem(key(),JSON.stringify({time:Date.now(),requestId,title,description,landmark,latitude,longitude,locationSource,safetyReason,cannotTakeSafely}))}
    catch{setRemember(false);toast.error("Storage unavailable. Keep this page open.")}
  },[requestId,remember,title,description,landmark,latitude,longitude,locationSource,safetyReason,cannotTakeSafely]);
  const progressPercent = (currentStep / STEPS.length) * 100;
  const stepMeta = STEPS[currentStep - 1];

  const handleNext = () => {
    if(checking)return;
    if(conflict){
      toast.info("Choose the service that matches the issue in the category check.");
      return;
    }
    if(currentStep===3&&!selectedCategoryMeta){
      toast.info("Please update the description or use Browse services.");
      setCurrentStep(1);
      return;
    }
    if (currentStep === 1) {
      if (title.trim().length < 5) {
        toast.error("Please enter a title of at least 5 characters.");
        return;
      }
      if (description.trim().length < 20) {
        toast.error("Please describe the problem in at least 20 characters.");
        return;
      }
      if (!selectedCategoryMeta) {
        toast.error("Add more detail or use the service list below.");
        return;
      }
    }
    if (currentStep === 2) {
      if (latitude === null || longitude === null) {
        toast.error("Please choose a location on the map or tap 'Use my current location'.");
        return;
      }
      if (landmark.trim().length < 5) {
        toast.error("Please provide a street address or landmark of at least 5 characters.");
        return;
      }
    }
    if (currentStep === 3) {
      const isRequired = selectedCategoryMeta?.photo_rule === "required";
      if (isRequired && !photo && !cannotTakeSafely) {
        toast.error("A photo is required for this category. If you cannot take one safely, select 'I can't take a photo safely'.");
        return;
      }
      if (cannotTakeSafely && !photo && safetyReason.trim().length < 5) {
        toast.error("Please provide a short reason why you cannot take a photo safely.");
        return;
      }
    }
    setCurrentStep((prev) => Math.min(prev + 1, STEPS.length));
  };

  const handleBack = () => {
    setCurrentStep((prev) => Math.max(prev - 1, 1));
  };

  const handleSubmit = async () => {
    if(!selectedCategoryMeta||checking||conflict||busy)return;
    if (latitude === null || longitude === null) {
      toast.error("Location is missing. Please go back to step 2.");
      return;
    }

    setBusy(true);
    try {
      const client = getApiClient();
      if(!requestId) throw new Error("Please refresh the page and try again.");
      const result = await client.submit({
        client_request_id: requestId,
        title: title.trim(),
        description: description.trim(),
        category,
        latitude,
        longitude,
        location_text: landmark.trim(),
        location_source: locationSource,
        image_note: cannotTakeSafely && !photo ? safetyReason.trim() : undefined,
      });

      // Upload photo if selected
      if (photo) {
        try {
          const form = new FormData();
          form.append("file", photo);
          await client.upload(result.tracking_id, form);
        } catch {
          toast.warning("Report was saved, but the photo upload failed. You can add it later.");
        }
      }

      setRemember(false);
      try {localStorage.removeItem(key())}catch{/* Storage is optional. */}
      toast.success(`Report submitted. Reference: ${result.tracking_id}`);
      router.push(`/citizen/reports/${result.tracking_id}`);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Could not submit report. Please retry.";
      toast.error(msg);
    } finally {
      setBusy(false);
    }
  };

  const selectedCategoryMeta = categoriesList.find((c) => c.code === category);
  const photoTools=<div className="photo-tools">
    <p>A small preview goes to this portal for an AI suggestion. It is not saved by the prediction service. The attached photo is uploaded with your report.</p>
    <PhotoUploader photo={photo} disabled={busy} onProcessing={setProcessing}
      onPhotoSelected={file=>{
        if(photoCode&&override===photoCode)setOverride("");
        setPhoto(file);
        if(file){setCannotTakeSafely(false);setSafetyReason("")}
      }}/>
    {photo&&<>
      <EvidenceCheck photo={photo}/>
      <SceneReview scene={scene} codes={codes} photoCode={photoCode} mode={combined.mode}
        label={code=>categoriesList.find(c=>c.code===code)?.label??code}
        selected={conflict?"":category} choose={setOverride}/>
    </>}
    {!selectedCategoryMeta&&currentStep===3&&!checking&&<button type="button" className="btn btn-secondary" onClick={()=>setCurrentStep(1)}>Edit the description or browse services</button>}
  </div>;

  return (
    <ReadingContainer>
      {/* Back to Home Link */}
      <Link
        href="/citizen"
        className="btn-ghost"
        style={{
          display: "inline-flex",
          gap: "6px",
          padding: "6px 0",
          marginBottom: "16px",
          textDecoration: "none",
        }}
      >
        <ArrowLeft size={16} />
        <span>Back to my reports</span>
      </Link>

      <label className="draft-choice">
        <input type="checkbox" checked={remember} onChange={e=>{
          setRemember(e.target.checked);
          if(!e.target.checked){try{localStorage.removeItem(key())}catch{toast.error("Clear browser data to remove this draft.")}}
        }}/> Save a draft with location on this device for 24 hours. Photos are excluded. Avoid shared devices.
      </label>
      <div className="stepper-header">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
          <h1 style={{ fontSize: "1.75rem", fontWeight: 600, margin: 0 }}>What is the problem?</h1>
          <span className="text-muted tabular" style={{ fontSize: "0.875rem" }}>
            Step {currentStep} of {STEPS.length} · {stepMeta.name}
          </span>
        </div>
        <div className="stepper-progress">
          <div className="stepper-progress-fill" style={{ width: `${progressPercent}%` }} />
        </div>
      </div>

      <div className="card report-step" key={currentStep} style={{ padding: "clamp(20px, 3vw, 32px)" }}>
        {/* STEP 1: DETAILS */}
        {currentStep === 1 && (
          <div>
            <h2 style={{ fontSize: "1.25rem", marginBottom: "6px" }}>Describe the problem</h2>
            <p className="text-muted" style={{ marginBottom: "20px" }}>
              Provide clear details to help the field team locate and assess the issue.
            </p>

            <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
              <div className="form-group">
                <label htmlFor="title">Short title</label>
                <input
                  id="title"
                  type="text"
                  required
                  placeholder="e.g. Deep pothole near main bus stop curb"
                  value={title}
                  onChange={(e) => {setTitle(e.target.value);setOverride("")}}
                  maxLength={160}
                />
                <span className="text-muted" style={{ fontSize: "0.75rem", alignSelf: "flex-end" }}>
                  {title.length}/160
                </span>
              </div>

              <div className="form-group">
                <label htmlFor="description">Detailed description</label>
                <textarea
                  id="description"
                  required
                  rows={4}
                  placeholder="Describe the size, depth, how long it has been there, or any safety hazard observed..."
                  value={description}
                  onChange={(e) => {setDescription(e.target.value);setOverride("")}}
                  maxLength={2000}
                />
                <span className="text-muted" style={{ fontSize: "0.75rem", alignSelf: "flex-end" }}>
                  Min 20 characters ({description.length}/2000)
                </span>
                <Dictate append={words=>{setOverride("");setDescription(previous=>(previous+" "+words).trim().slice(0,2000))}}/>
                {!title.trim()&&description.trim().length>=20&&<button type="button" className="btn-secondary"
                  onClick={()=>{setTitle(mask(description.trim()).split(/[.!?।\n]/)[0].split(/\s+/).slice(0,10).join(" ").slice(0,120));setOverride("")}}>Use opening words as title</button>}
                {(mask(title)!==title||mask(description)!==description)&&<aside className="privacy-check" role="status">
                  <strong>Possible contact information</strong>
                  <p>Check for email addresses or long numbers before sharing. You can edit the text or mask the matches.</p>
                  <button className="btn-secondary" type="button" onClick={()=>{setTitle(mask(title));setDescription(mask(description));setOverride("")}}>Mask contact details</button>
                </aside>}
                <details className="early-photo" open={photo?true:undefined}>
                  <summary>Compare with a photo · Optional</summary>
                  {photoTools}
                </details>
                <section className="topic-result">
                  <div role="status">
                    {catalogError ? "Services could not load." : !categoriesList.length ? "Loading services…" :
                      !ready ? "We’ll identify the service from your title and description." :
                      checking ? "Checking evidence…" : conflict ? "Review the two suggestions above." :
                      selectedCategoryMeta ? <strong>{override ? "Your correction" : predicted ? "Predicted category" : "From the directory"} · {selectedCategoryMeta.label}</strong> :
                      result?.unavailable ? "Automatic matching is unavailable. Retry or use the service list." :
                      result?.codes.length ? "Several issues found. Describe one issue per report." :
                      "No clear match yet. Add a specific detail, such as a pothole or a blocked drain."}
                  </div>
                  {catalogError && <button type="button" className="btn-secondary" onClick={loadCategories}>Retry</button>}
                  {ready && !checking && categoriesList.length > 0 && <>
                    {result?.unavailable && !override && <button type="button" className="btn-secondary" onClick={loadCategories}>Retry</button>}
                    <details>
                      <summary>{selectedCategoryMeta ? "Correct this match" : "Browse services"}</summary>
                      <select aria-label="Service correction" value={override} onChange={e=>setOverride(e.target.value)}>
                        <option value="">Automatic match</option>
                        {categoriesList.map(item=><option key={item.code} value={item.code}>{item.label}</option>)}
                      </select>
                    </details>
                  </>}
                </section>
              </div>
            </div>
          </div>
        )}

        {/* STEP 2: LOCATION (Where is it?) */}
        {currentStep === 2 && (
          <div>
            <h2 style={{ fontSize: "1.25rem", marginBottom: "6px" }}>Where is it?</h2>
            <p className="text-muted" style={{ marginBottom: "20px" }}>
              Use your device location or adjust the pin directly on the map.
            </p>

            <LocationPicker
              latitude={latitude}
              longitude={longitude}
              accuracy={accuracy}
              locationSource={locationSource}
              landmark={landmark}
              onLocationChange={(lat, lng, source, acc) => {
                setLatitude(lat);
                setLongitude(lng);
                setLocationSource(source);
                if (acc !== undefined) setAccuracy(acc);
              }}
              onLandmarkChange={(text) => setLandmark(text)}
            />
          </div>
        )}

        {/* STEP 3: PHOTO STEP */}
        {currentStep === 3 && (
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: "6px" }}>
              <h2 style={{ fontSize: "1.25rem", margin: 0 }}>Add a photo</h2>
              {selectedCategoryMeta?.photo_rule && (
                <span
                  style={{
                    fontSize: "0.75rem",
                    fontWeight: 600,
                    padding: "2px 8px",
                    borderRadius: "10px",
                    backgroundColor:
                      selectedCategoryMeta.photo_rule === "required"
                        ? "var(--priority-high-subtle, rgba(194, 84, 10, 0.1))"
                        : "var(--bg-subtle)",
                    color:
                      selectedCategoryMeta.photo_rule === "required"
                        ? "var(--priority-high, #C2540A)"
                        : "var(--text-muted)",
                  }}
                >
                  {selectedCategoryMeta.photo_rule === "required"
                    ? "Photo required"
                    : selectedCategoryMeta.photo_rule === "recommended"
                    ? "Photo recommended"
                    : "Photo optional"}
                </span>
              )}
            </div>
            <p className="text-muted" style={{ marginBottom: "20px" }}>
              {selectedCategoryMeta?.photo_rule === "required"
                ? "A photo is required for this category so officers can verify and dispatch the right team."
                : "A photo helps field workers identify the scale of work needed."}
            </p>

            {photoTools}
            {photo && (
              <div
                style={{
                  marginTop: "12px",
                  padding: "10px 14px",
                  borderRadius: "var(--radius-sm)",
                  backgroundColor: "var(--bg-subtle)",
                  border: "1px solid var(--border)",
                  fontSize: "13px",
                  color: "var(--text-muted)",
                  lineHeight: 1.5,
                }}
              >
                Check that the photo shows the issue clearly. Avoid faces, vehicle numbers and personal documents.
              </div>
            )}

            {/* Calm link: I can't take a photo safely */}
            {!photo && (
              <div style={{ marginTop: "16px" }}>
                {!cannotTakeSafely ? (
                  <button
                    type="button"
                    onClick={() => setCannotTakeSafely(true)}
                    className="btn-ghost"
                    style={{
                      fontSize: "0.85rem",
                      color: "var(--primary)",
                      padding: "4px 0",
                      background: "none",
                      border: "none",
                      cursor: "pointer",
                      textDecoration: "underline",
                    }}
                  >
                    I can&apos;t take a photo safely
                  </button>
                ) : (
                  <div
                    style={{
                      padding: "14px",
                      border: "1px solid var(--border)",
                      borderRadius: "var(--radius-sm)",
                      backgroundColor: "var(--bg-subtle)",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                      <label htmlFor="safety-reason" style={{ fontSize: "0.825rem", fontWeight: 600, color: "var(--text-ink)" }}>
                        Why can&apos;t you take a photo safely?
                      </label>
                      <button
                        type="button"
                        onClick={() => {
                          setCannotTakeSafely(false);
                          setSafetyReason("");
                        }}
                        className="btn-ghost"
                        style={{ fontSize: "0.75rem", padding: "2px 6px" }}
                      >
                        Cancel
                      </button>
                    </div>
                    <input
                      id="safety-reason"
                      type="text"
                      placeholder="e.g. Heavy traffic, night time, flood waters"
                      value={safetyReason}
                      onChange={(e) => setSafetyReason(e.target.value)}
                      style={{
                        width: "100%",
                        padding: "8px 10px",
                        fontSize: "0.85rem",
                        borderRadius: "var(--radius-sm)",
                        border: "1px solid var(--border)",
                        boxSizing: "border-box",
                      }}
                    />
                    <span style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginTop: "4px", display: "block" }}>
                      Your report will proceed directly for officer manual review.
                    </span>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {/* STEP 4: REVIEW */}
        {currentStep === 4 && (
          <div>
            <h2 style={{ fontSize: "1.25rem", marginBottom: "6px" }}>Review your report</h2>
            <p className="text-muted" style={{ marginBottom: "24px" }}>
              Confirm the details below before submitting.
              {photo&&<span className="review-source">{override?"You chose the category.":combined.mode==="agree"?"Both your description and photo suggest this service.":combined.mode==="overlap"?"The photo narrowed down the services in your description.":combined.mode==="image"?"This suggestion comes from the photo.":"The photo did not determine your category."}</span>}
            </p>

            <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  paddingBottom: "12px",
                  borderBottom: "1px solid var(--border)",
                }}
              >
                <div>
                  <span className="text-muted" style={{ fontSize: "0.75rem", display: "block" }}>
                    Category
                  </span>
                  <span style={{ fontWeight: 500 }}>{selectedCategoryMeta?.label}</span>
                </div>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => setCurrentStep(1)}
                  style={{ minHeight: "32px", fontSize: "0.8125rem" }}
                >
                  Change
                </button>
              </div>

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  paddingBottom: "12px",
                  borderBottom: "1px solid var(--border)",
                }}
              >
                <div style={{ minWidth: 0, paddingRight: "12px" }}>
                  <span className="text-muted" style={{ fontSize: "0.75rem", display: "block" }}>
                    Summary
                  </span>
                  <span style={{ fontWeight: 500, display: "block", overflowWrap: "anywhere" }}>
                    {title}
                  </span>
                  <p
                    className="text-muted"
                    style={{
                      fontSize: "0.8125rem",
                      marginTop: "4px",
                      margin: "4px 0 0",
                      overflowWrap: "anywhere",
                    }}
                  >
                    {description}
                  </p>
                </div>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => setCurrentStep(1)}
                  style={{ minHeight: "32px", fontSize: "0.8125rem", flexShrink: 0 }}
                >
                  Change
                </button>
              </div>

              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  paddingBottom: "12px",
                  borderBottom: "1px solid var(--border)",
                }}
              >
                <div>
                  <span className="text-muted" style={{ fontSize: "0.75rem", display: "block" }}>
                    Location
                  </span>
                  <span style={{ fontWeight: 500, display: "block" }}>{landmark}</span>
                  {latitude !== null && longitude !== null && (
                    <span
                      className="text-muted tabular"
                      style={{ fontSize: "0.8125rem", display: "block", marginTop: "2px" }}
                    >
                      {latitude.toFixed(4)}° N, {longitude.toFixed(4)}° E
                      {accuracy ? ` · accurate to about ${Math.round(accuracy)} m` : ""}
                      {` · from ${locationSource}`}
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => setCurrentStep(2)}
                  style={{ minHeight: "32px", fontSize: "0.8125rem" }}
                >
                  Change
                </button>
              </div>

              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <div>
                  <span className="text-muted" style={{ fontSize: "0.75rem", display: "block" }}>
                    Photo
                  </span>
                  <span style={{ fontWeight: 500 }}>
                    {photo ? `${photo.name} (${(photo.size / (1024 * 1024)).toFixed(2)} MB)` : "No photo added"}
                  </span>
                </div>
                <button
                  type="button"
                  className="btn-ghost"
                  onClick={() => setCurrentStep(3)}
                  style={{ minHeight: "32px", fontSize: "0.8125rem" }}
                >
                  Change
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Stepper Navigation Buttons */}
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginTop: "32px",
            paddingTop: "20px",
            borderTop: "1px solid var(--border)",
          }}
        >
          {currentStep > 1 ? (
            <button type="button" className="btn btn-secondary" onClick={handleBack} disabled={busy||processing}>
              <ArrowLeft size={16} />
              <span>Back</span>
            </button>
          ) : (
            <div />
          )}

          {currentStep < STEPS.length ? (
            <button type="button" className="btn btn-primary" onClick={handleNext} disabled={checking}>
              <span>Next</span>
              <ArrowRight size={16} />
            </button>
          ) : (
            <button type="button" className="btn btn-primary" onClick={handleSubmit} disabled={busy}>
              <CheckCircle size={16} />
              <span>{busy ? "Submitting…" : "Submit report"}</span>
            </button>
          )}
        </div>
      </div>
    </ReadingContainer>
  );
}
