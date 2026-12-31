#!/bin/bash
# NASA-Animation (Goddard / Conceptual Image Lab, gemeinfrei) holen und in Einzelbilder zerlegen
set -e
cd "$(dirname "$0")/../.."
Z=cache/silvester/grb; mkdir -p $Z
curl -s -m 180 -o $Z/a.mp4 https://assets.science.nasa.gov/content/dam/science/cds/svs/a010000/a014300/a014317/Gamma-ray_Burst_Animation_MkII_1080.mp4
ffmpeg -v error -y -i $Z/a.mp4 -vf fps=30 -q:v 3 $Z/%04d.jpg </dev/null; rm $Z/a.mp4
