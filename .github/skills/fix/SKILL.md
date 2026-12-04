---
name: fix
description: "Fix bugs and errors in code"
disable-model-invocation: true
---
# Fix Bug

Analyze and fix the issue in the code.

{{#if selection}}
## Code with Issue

```
{{{ selection }}}
```
{{/if}}

## Analysis Steps

1. **Identify** - What's the root cause?
2. **Explain** - Why does this cause the problem?
3. **Fix** - Provide corrected code
4. **Prevent** - How to avoid this in the future?

## Error Context

If you have error messages or stack traces, please share them for better diagnosis.
