## Summary

<!-- What changed and why? -->

## Type

- [ ] Bug fix
- [ ] New feature / improvement
- [ ] Documentation / deployment
- [ ] Tests only

## Verification

- [ ] `python -X utf8 -m unittest discover -s tests -v`
- [ ] `ruff check .`
- [ ] `python -m build` (when packaging changed)
- [ ] UI verified in a browser (when UI changed)

## Checklist

- [ ] No secrets, `.env`, databases, backups, or personal memory content committed
- [ ] Docs/index updated if behavior or configuration changed
- [ ] Backward compatibility considered for existing MCP clients and API tokens
