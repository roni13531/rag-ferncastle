"""Fixed settings of the Ferncastle support bot. Each value is defined here and nowhere else."""
from datetime import date

# "Today" for every calculation. The data is frozen, so today is too.
# In a real system this would be date.today().
TODAY = date(2027, 2, 15)

# Schemas: the orders (loaded by data/ferncastle_seed.sql) and the vector store
# (created by sql/ferncastle_rag_setup.sql). They are kept apart because the seed
# script drops and recreates the ferncastle schema.
ORDERS_SCHEMA = "ferncastle"
RAG_SCHEMA = "ferncastle_rag"

# Retrieval. Must match notebooks/1-index-policy.ipynb.
EMBEDDING_MODEL = "text-embedding-3-small"
RETRIEVAL_K = 5
