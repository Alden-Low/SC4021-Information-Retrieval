#!/bin/sh
set -eu

echo "Checking if Solr is up..."
until curl -s "http://solr:8983/solr/steam/admin/ping" | grep -q "OK"; do
  echo "Solr is not ready yet... sleeping"
  sleep 3
done

echo "Solr is up! Defining Steam attributes..."

curl -sS -X POST -H 'Content-type:application/json' --data-binary '{
  "add-field": [
    { "name": "appid", "type": "pint", "stored": true },
    { "name": "game_name", "type": "string", "stored": true, "docValues": true },
    { "name": "genre", "type": "string", "stored": true },
    { "name": "language", "type": "string", "stored": true },
    { "name": "playtime_minutes", "type": "pint", "stored": true },
    { "name": "review_id", "type": "string", "stored": true, "docValues": true },
    { "name": "review_text", "type": "text_en", "stored": true },
    { "name": "steam_vote", "type": "boolean", "stored": true, "docValues": true },
    { "name": "timestamp_created", "type": "pdate", "stored": true },
    { "name": "timestamp_updated", "type": "pdate", "stored": true },

    { "name": "review_text_terms", "type": "string", "stored": false, "multiValued": true, "docValues": true },
    { "name": "review_tokens", "type": "string", "stored": false, "multiValued": true, "docValues": true, "indexed": true }
  ],
  "add-copy-field": [
    { "source": "review_text", "dest": "review_text_terms" }
  ]
}' "http://solr:8983/solr/steam/schema"

echo "Attributes defined successfully."