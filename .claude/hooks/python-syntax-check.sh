#!/bin/bash
input=$(cat)
file=$(echo "$input" | python3 -c "import json,sys; print(json.load(sys.stdin).get('tool_input',{}).get('file_path',''))" 2>/dev/null || echo "")

if [[ "$file" =~ \.py$ ]]; then
    python3 -m py_compile "$file" 2>&1
fi
