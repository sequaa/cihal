#!/bin/bash
# Usage: ./scripts/ingest_urls.sh urls.txt
# URL file format: one YouTube URL per line

set -e

URL_FILE="${1:-urls.txt}"
API_URL="${2:-http://localhost:8000/api/v1/youtube/ingest}"

if [ ! -f "$URL_FILE" ]; then
    echo "Error: File '$URL_FILE' not found"
    echo "Usage: $0 <url_file> [api_url]"
    exit 1
fi

TOTAL=$(grep -c . "$URL_FILE" || echo 0)
CURRENT=0
SUCCESS=0
FAILED=0

echo "Starting ingestion of $TOTAL URLs from $URL_FILE"
echo "API: $API_URL"
echo "---"

while IFS= read -r url || [ -n "$url" ]; do
    # Skip empty lines and comments
    [[ -z "$url" || "$url" =~ ^# ]] && continue

    CURRENT=$((CURRENT + 1))
    echo "[$CURRENT/$TOTAL] Processing: $url"

    RESPONSE=$(curl -s -X POST "$API_URL" \
        -H "Content-Type: application/json" \
        -d "{\"url\": \"$url\"}")

    STATUS=$(echo "$RESPONSE" | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
    VIDEO_ID=$(echo "$RESPONSE" | grep -o '"video_id":"[^"]*"' | cut -d'"' -f4)

    if [ "$STATUS" = "completed" ]; then
        SUCCESS=$((SUCCESS + 1))
        echo "  ✓ $VIDEO_ID - completed"
    else
        FAILED=$((FAILED + 1))
        ERROR=$(echo "$RESPONSE" | grep -o '"error":"[^"]*"' | cut -d'"' -f4)
        echo "  ✗ $VIDEO_ID - $STATUS: $ERROR"
    fi

    # Small delay to avoid rate limiting
    sleep 1
done < "$URL_FILE"

echo "---"
echo "Done! Success: $SUCCESS, Failed: $FAILED"
