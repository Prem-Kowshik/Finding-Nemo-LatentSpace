#!/bin/bash
# usage: fetch.sh <commit_sha> <path>  -> streams raw file to stdout via blob API
G=~/.local/bin/gh; R=repos/ydos3/FindingNemo
sha=$($G api "$R/contents/$2?ref=$1" --jq .sha)
$G api "$R/git/blobs/$sha" -H "Accept: application/vnd.github.raw"
