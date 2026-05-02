#!/bin/bash
set -e

# Inputs
VERSION=${INPUT_VERSION}
VERSION_KEY=${INPUT_VERSION_KEY}
URL=${INPUT_URL}
RETRIES=${INPUT_RETRIES}
WAIT_TIME=${INPUT_WAIT_TIME}

if [ -z "$VERSION" ] || [ -z "$URL" ]; then
    echo "Error: VERSION and URL must be provided."
    exit 1
fi

echo "Version: $VERSION, Version key: $VERSION_KEY, URL: $URL, Retries: $RETRIES, Wait time: $WAIT_TIME"

attempt=0
while [ $attempt -lt $RETRIES ]; do
    echo "Attempt $((attempt+1)): Fetching $URL"
    response=$(curl -s --fail "$URL" || true)
    if [ -n "$response" ]; then
        value=$(echo "$response" | jq -r ".$VERSION_KEY")
        if [ "$value" == "null" ]; then
            echo "Error: Key '$VERSION_KEY' not found in response."
        else
            if [ "$value" == "$VERSION" ]; then
                echo "Version validated successfully!"
                exit 0
            else
                echo "Version mismatch: Expected $VERSION, but got $value"
            fi
        fi
    else
        echo "Request failed, response empty or invalid."
    fi
    attempt=$((attempt+1))
    if [ $attempt -lt $RETRIES ]; then
        echo "Retrying in $WAIT_TIME seconds..."
        sleep $WAIT_TIME
    fi
done

echo "Failed to validate version after $RETRIES attempts."
exit 1
