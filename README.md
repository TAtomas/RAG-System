# mini-rag

This is a minimal implementation of the RAG model for question answering.

## Book chunking

The `/api/v1/data/process/{project_id}` endpoint splits each book page into
paragraph-aware chunks. It recognizes explicit chapter/section headings,
joins line breaks produced by OCR within paragraphs, and keeps the source
page, file name, section and chunk order in metadata. OCR spelling and dates
are not changed. The default `chunk_size` is 2000 characters with a 250
character overlap; both can be adjusted in the process request. Set
`do_reset` when reprocessing a project to avoid duplicate stored chunks, then
rebuild its vector index with `/api/v1/nlp/index/push/{project_id}`.

## Retrieval

Search and question answering use hybrid retrieval: dense Qdrant similarity
plus BM25 matching of names and terms in stored chunk text. Reciprocal rank
fusion merges both candidate lists, and results include the chunk's source
metadata. The lexical side scans the local Qdrant collection at query time;
for large book collections, replace it with a dedicated sparse or full-text
index before production use. Existing collections do not need reindexing.

## Requirements

- Python 3.8 or later

#### Install Python using MiniConda

1) Download and install MiniConda from [here](https://docs.anaconda.com/free/miniconda/#quick-command-line-install)
2) Create a new environment using the following command:
```bash
$ conda create -n mini-rag python=3.8
```
3) Activate the environment:
```bash
$ conda activate mini-rag-app
```

### (Optional) Setup you command line interface for better readability

```bash
export PS1="\[\033[01;32m\]\u@\h:\w\n\[\033[00m\]\$ "
```

## Installation

### Install the required packages

```bash
$ pip install -r requirements.txt
```

### Setup the environment variables

```bash
$ cp .env.example .env
```

Set your environment variables in the `.env` file. Like `OPENAI_API_KEY` value.
## Run docker 

```bash
$ cd  docker
$ cp .env.example .env
```
 - update `.env` with your credentials


## Run the FastAPI server

```bash
$ uvicorn main:app --reload --host 0.0.0.0 --port 5000
```

## POSTMAN Collection 
Download the POSTMAN collection from [/assest/mini-rag-app.postman_collection.json](/assest/mini-rag-app.postman_collection.json)
