#!/bin/bash
input=$(cat)
file=$(echo "$input" | python3 -c "import json,sys; print(json.load(sys.stdin).get('tool_input',{}).get('file_path',''))" 2>/dev/null || echo "")

if echo "$file" | grep -qE "(^|/)\.env(\.|$)"; then
    echo '{"decision":"block","reason":".env files contain API credentials. Reference variable names from documentation or CLAUDE.md instead of reading the file."}'
    exit 1
fi
