# Knowledge retrieval
In Knowledge, import selectable PDF, DOCX paragraphs or UTF-8 text. Chunk size accepts 100 to 3,000 characters with at most half overlap. Re-uploading a name increments its document version. Deleting a source rebuilds the current index. Historic revisions and their citations remain accessible to the owner. There is no secure erasure across snapshots.

## Index and scoring
Up to 2,000 document chunks plus 2,000 other passages are indexed. Text is represented with unigram and bigram TF-IDF. The BM25 implementation uses k1 of 1.2, b of 0.75 and positive smoothed IDF. Semantic mode uses normalized all-MiniLM-L6-v2 embeddings on CPU. Model loading is offline, cached per process. The sparse matrix, counts and optional dense vectors are saved with the project revision. Build the semantic index again after document changes.

Filter by source substring before ranking. Cosine similarity supplies vector scores. Hybrid search combines positive lexical ranks and semantic similarities over 0.32 using reciprocal rank fusion with offset 60. Optional reranking prioritizes unique query term coverage. Top passages are quoted with source IDs. The threshold is heuristic. Matching words can still be irrelevant. No retrieved text executes a tool.

## Evaluation
Five synthetic queries over six references test retrieval at two. Precision divides relevant retrieved items by two. Recall divides by all relevant references. MRR averages reciprocal first relevant rank. Hit rate counts queries with at least one match. NDCG normalizes discounted gain against the ideal ordering. Assess real applications with independently labeled, representative queries.
