#!/bin/sh
exec ffmpeg -y -i "$1" -c:v libx264 -crf 20 -preset veryfast -movflags +faststart "$2"
