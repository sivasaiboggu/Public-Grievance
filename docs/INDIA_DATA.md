> Historical baseline. See the [India research run](DATASETS.md) for the latest results and release limits.

# Municipal data and evaluation

## Bengaluru complaints

The [Bengaluru Civic Complaints Analytics project](https://github.com/sharmila-udaiyar/bengaluru-civic-complaints-analytics/tree/299d9eae0b971c62eade7059b1985cc6c7327369) provides a cleaned copy of the I Change My City complaint log from January 2019 to July 2022. The download contains personal and location information. Keep it under the ignored datasets directory, restrict access and remove it after training. Check the upstream terms before reuse outside a classroom. The repository contains no exported resident descriptions, coordinates or addresses from this training set.

Of 16,038 rows, 15,217 descriptions survived cleaning. The pipeline strips numbers, email addresses and web links, lowercases and normalizes spaces, removes flagged duplicates and descriptions shorter than 12 characters, merges identical descriptions and drops conflicting targets. This is partial redaction. Names can remain in local inputs. The public compact classifier uses hashed word buckets observed in at least 12 training descriptions. Hashing alone does not guarantee anonymity.

| Training target | Subcategory IDs | Retained |
| --- | --- | ---: |
| Road damage | 66, 67, 594 | 3,722 |
| Waste | 155, 433, 442, 444, 538, 540, 609, 610, 713 | 3,712 |
| Waterlogging | 56 | 221 |
| Manhole and drain maintenance | 63, 349, 542 | 88 |
| Other | Remaining subcategories | 7,474 |

These are proxies. A resurfacing request can describe an intact road. A manhole maintenance request can describe a blocked drain with its cover in place. The labels describe one issue per complaint. They cannot establish how well the app detects several issues at once.

[Shared split code](../ml/bengaluru.py) groups the first 60 normalized characters and uses five stratified group folds with seed 42. One fold is reserved for testing, one for threshold selection and three for fitting. Similar reports with different openings may cross folds. The separately reviewed [CivicComp-HiEn collection](https://github.com/MeenalSinha/CivicAI/tree/348b6a8037c76c06a5a94cf9864951f841aea853/ai-service/training) contains 29,137 derived examples with parallel translations and inconsistent labels. It was excluded from training and testing. The two counts cannot be added as independent samples.

## How suggestions work

The app always lets a resident select a category. It checks a small vocabulary in English, Hindi, Kannada, Malayalam and Telugu. Language coverage is limited. Independently, the compact logistic classifier uses binary word features with L2 normalization. An optional IndicBERTv2 encoder uses the first 32 tokens of each of up to eight clauses. The optional encoder skips clauses with fewer than 12 normalized characters or two words. Short keywords still work. Its final LayerNorm scale and shift are trainable along with the linear classifier. The preceding transformer weights are frozen. Masked mean pooling lets the trainer cache the normalized features once because the last affine transformation commutes with averaging.

For each model and category, thresholds start at 0.55 and rise in 0.05 steps through 0.95. The first threshold reaching 80% precision with at least ten validation predictions is used. A threshold of 1.1 suppresses a category that does not qualify. Abstentions count as other in the thresholded results. The [compact model](../ml/topics_metrics.json) reached 72.2% F1 for road damage and 83.2% for waste on 3,043 held-out descriptions. Neither rare class passed the compact model's validation gate. Metrics apply to single descriptions before clause splitting and keyword rules. They do not establish accuracy in any other language or city.

## Results on the same held-out reports

Both training runs used 9,131 descriptions for fitting, 3,043 for threshold selection and 3,043 for testing. These F1 scores include abstentions. The deployed interface also uses keywords, so the scores do not measure the complete interface.

| Model | Road damage | Waste | Waterlogging | Drain maintenance |
| --- | ---: | ---: | --- | --- |
| [Compact classifier](../ml/topics_metrics.json) | 72.2% | 83.2% | Suppressed | Suppressed |
| [IndicBERTv2](../ml/indic_metrics.json) | 70.2% | 81.4% | Suppressed | Suppressed |

IndicBERTv2 used class weights proportional to the inverse square root of the training counts. AdamW tuned the last normalization and classifier for 24 epochs with a batch size of 128 and learning rate of 0.003. The rare classes had just 44 and 18 positives in the test fold. Before thresholding, IndicBERTv2 reached 11.6% F1 for waterlogging and 23.3% for drain maintenance.

## Reproduce the text runs

Use Python 3.12 and the repository root. Set up the backend first. On a CPU-only machine install the CPU PyTorch wheel before installing optional dependencies.

```sh
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e './backend[indic,semantic]' scikit-learn==1.8.0 numpy==2.3.5
python ml/fetch.py --bengaluru --indic
python ml/train_topics.py
python ml/train_indic.py
```

The [AI4Bharat checkpoint](https://huggingface.co/ai4bharat/IndicBERTv2-MLM-only/tree/8598f13fe52443bc3fc054fcd665944560145b5c) is downloaded separately. Fetching just the checkpoint requires only the --indic flag. The loader uses the local tokenizer and tensor weights. Production requests never fetch missing assets. The topic endpoint uses the smaller model when the encoder is absent.

## Field evidence

Field uploads in inline mode record per-photo scores separately from resident photo suggestions. Staff can also request a recheck. The reviewer compares the latest after image with a preceding before image, checks for visually similar evidence, then compares decisions from matching versions of the same category model. The result cannot establish camera alignment, location or repair quality. Jobs and complaints keep their existing officer approval steps.

The [Uttar Pradesh Environment Department report](https://www.greentribunal.gov.in/sites/default/files/news_updates/REPORT%20BY%20ENVIRONMENT%20DEPARTMENT%2C%20UP%20IN%20OA%20NO.%20593%20of%202017%20PARYAVARAN%20SURAKSHA%20SAMITI%20VS%20UOI.pdf#page=53) supplies five published garbage cleanup examples. These are positive examples with changing camera angles and overlays. They contain no controlled examples of failed work. We use them only to inspect model behaviour, without inferring independent verification or training a resolution classifier. A useful training set needs linked photos, site IDs and independently reviewed labels for complete, partial, unresolved and incomparable cases. Keep all views from a site together when splitting.
