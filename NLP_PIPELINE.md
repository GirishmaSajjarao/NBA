# Language processing
Confirm free-text fields. English normalization lowercases, expands contracted negation, extracts words and preserves selected negative terms during stop-word removal. WordNet lemmatization is used when its corpus is installed. No automatic corpus download occurs.

The keyword explorer ranks unigrams through trigrams by mean TF-IDF and supplies counts, document frequency and example rows. Confirm context manually. K-means groups up to 3,000 remarks by sparse document vectors. Top centroid terms describe a cluster without assigning business intent. Optional VADER is appropriate only for English opinion text after validation.

For supervised text prediction include text in the confirmed predictors. The training vocabulary is learned separately inside each fold. Document length and word counts complement the sparse features. Unknown terms have no trained weight. The knowledge search uses a separate corpus and cannot change the model.

## React language tools
Build the Knowledge index before clustering. MiniLM provides optional CPU vectors. K-means clusters indexed passages and cosine nearest-neighbor distance below 0.08 flags a possible duplicate. Verify flags manually. The optional English spaCy model extracts entities from up to 300 remarks. Supervised intent classification uses confirmed labels and the text feature pipeline.
