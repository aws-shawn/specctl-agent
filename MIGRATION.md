# Migration from Legacy Specctl to Specctl Agent

**Date**: December 5, 2024

## Summary

The legacy CLI-based `specctl` tool has been archived and replaced with the new AI-powered `specctl_agent`. This document explains the changes and migration path.

## What Changed

### Archived Components

The following legacy components have been moved to the `archive/` directory:

1. **specctl/** - Original Python CLI implementation
2. **bin/** - Helper scripts (migrate.sh, etc.)
3. **docs/** - Legacy documentation
4. **tests/** - Legacy test fixtures (now available in archive for reference)
5. **setup.py** - Legacy package setup
6. **mkdocs.yml** - Documentation configuration
7. **pyproject.toml** - Legacy project configuration

### Active Components

The following components remain active:

1. **specctl_agent/** - New AI agent implementation
2. **terraform/** - Terraform modules (required for both old and new)
3. **requirements.txt** - Updated dependencies
4. **pytest.ini** - Test configuration
5. **README.md** - Updated documentation
6. **LICENSE, NOTICE, CODE_OF_CONDUCT.md, CONTRIBUTING.md** - Project governance

## Why the Change?

### Limitations of Legacy Tool

The original `specctl` CLI had several limitations:

1. **Complex CLI Interface**: Required memorizing many flags and options
2. **Limited Error Handling**: Cryptic error messages
3. **No Context Awareness**: Each command was isolated
4. **Manual Workflow**: Users had to chain multiple commands
5. **Limited Testing**: Basic unit tests only

### Benefits of Specctl Agent

The new `specctl_agent` provides:

1. **Natural Language Interface**: "Convert my K8s deployment to ECS" instead of complex flags
2. **AI-Powered Intelligence**: LLM understands context and intent
3. **Conversational**: Multi-turn interactions for complex workflows
4. **Better Testing**: Property-based tests ensure correctness
5. **Modern Architecture**: Modular, extensible design
6. **Comprehensive Validation**: Input validation before transformation
7. **Better Error Messages**: Clear, actionable feedback

## Migration Guide

### For Users

#### Old Way (Legacy CLI)
```bash
specctl -m k2e -s ./k8s/deployment.yaml -o ./output -d ./terraform
```

#### New Way (Agent)
```python
from specctl_agent import SpecctlAgent

agent = SpecctlAgent()
agent.process_request(
    "Convert my Kubernetes deployment in ./k8s/deployment.yaml to ECS format"
)
```

Or even simpler:
```python
agent.process_request("Convert ./k8s/deployment.yaml to ECS")
```

### For Developers

#### Code Migration

**No migration needed!** The `specctl_agent` is a complete rewrite with no dependencies on the legacy code.

If you were importing from the old `specctl` module:
```python
# Old (no longer works)
from specctl.k8s2ecs import convert_deployment

# New
from specctl_agent.parsers.k8s_parser import KubernetesParser
from specctl_agent.generators.ecs_generator import ECSGenerator
```

#### Test Fixtures

Legacy test fixtures are available in `archive/tests/` for reference. The new agent has its own test suite in `specctl_agent/tests/`.

### Terraform Modules

**No changes required!** The Terraform modules in `terraform/` directory work with both the legacy tool and the new agent.

## Feature Comparison

| Feature | Legacy Specctl | Specctl Agent |
|---------|---------------|---------------|
| Interface | CLI flags | Natural language |
| Kubernetes → ECS | ✅ | ✅ |
| ECS → Kubernetes | ✅ | ✅ |
| Docker Compose → K8s | ✅ | ✅ |
| Terraform Generation | ✅ | ✅ |
| AWS Integration | ✅ | ✅ |
| Multi-turn Conversations | ❌ | ✅ |
| Context Awareness | ❌ | ✅ |
| Input Validation | Basic | Comprehensive |
| Error Messages | Basic | Detailed |
| Testing | Unit tests | Unit + Property-based |
| Code Coverage | ~60% | 81% |
| Extensibility | Limited | High |

## Accessing Legacy Code

If you need to reference or restore the legacy code:

```bash
# View archived code
ls archive/

# Restore specific component
cp -r archive/specctl .

# View legacy documentation
cat archive/docs/k8s2ecs.md
```

## Support

### For Legacy Tool Issues

The legacy tool is no longer actively maintained. Please migrate to `specctl_agent`.

### For New Agent Issues

- **GitHub Issues**: [Report bugs or request features](https://github.com/awslabs/specctl/issues)
- **Documentation**: See README.md and specctl_agent/README.md
- **Examples**: Check the examples in the main README

## Timeline

- **December 5, 2024**: Legacy code archived, new agent becomes primary
- **Future**: Legacy code may be removed in a future major version

## Questions?

See the main [README.md](README.md) for detailed documentation on the new agent, or check [archive/README.md](archive/README.md) for information about the archived legacy code.
