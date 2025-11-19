#!/bin/bash


if ! command -v python3 &> /dev/null; then
    echo " Error: Python 3 is not installed"
    exit 1
fi

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirement.txt
