# AI Context for Future Development

## Product Summary

AI Vision Studio is a no-code AI platform for creating, training, evaluating, and deploying vision and multimodal models. It is designed for both technical and non-technical users and emphasizes guided workflows and low-friction setup.

## Primary Objectives

- Remove the need for command-line ML work from the main user journey
- Provide a unified platform for data, training, and deployment
- Support enterprise governance and collaboration

## Key Design Constraints

- The product must feel simple enough for beginners but powerful enough for advanced users
- Training tasks should be asynchronous and resilient
- User experience should focus on guided progress and real-time feedback
- The architecture must support cloud GPU as well as enterprise deployment patterns

## Suggested Implementation Priorities

1. Build the core dataset and project experience first
2. Make training jobs queue-based and observable
3. Add evaluation and deployment as separate but tightly connected stages
4. Introduce AI assistant guidance after the core pipeline is stable
