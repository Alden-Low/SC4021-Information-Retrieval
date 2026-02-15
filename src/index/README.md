# Solr Backend Setup

## 1️. Install Requirements

- Install Java 17+
- Download and extract Solr 9.10.1
- Install Python 3.10+

---

## 2️. Setup Python Environment

From project root:

```
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

---

## 3️. Copy Solr Config

Copy the `solr_conf/` folder from this project into:

```
solr-9.10.1/server/solr/configsets/steam_config/conf
```

---

## 4️. Create Core

Open terminal inside Solr folder:

```
cd solr-9.10.1
```

Create the core:

```
bin\solr.cmd create -c steam -d steam_config
```

This ensures all required fields are created automatically.

---

## 5️. Start Solr

```
bin\solr.cmd start
```

Open:

```
http://localhost:8983/solr/
```

---

## 6️⃣ Index Data

From project root:

```
python index_to_solr.py
```

---

## 7️⃣ Verify

```
http://localhost:8983/solr/steam/select?q=*:*&rows=0&wt=json
```

Expected:
```
"numFound": 18000
```