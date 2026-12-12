# Contributing to IBRANT

Thank you for your interest in improving IBRANT. Contributions that make the platform more reliable, secure, accessible, or useful for learners are welcome.

## Before you start

- Read the project overview and setup instructions in [README.md](README.md).
- For deployment and environment configuration, consult [DEPLOYMENT.md](DEPLOYMENT.md).
- Check existing issues and pull requests so work is not duplicated.
- For a substantial change, open an issue first to discuss the proposed approach.

## Contribution workflow

1. Fork the repository and clone your fork.
2. Create a focused branch from the current `main` branch.
3. Make a small, clearly scoped change.
4. Run the relevant checks for the part of the project you changed.
5. Update documentation when setup steps, configuration, or behavior changes.
6. Push your branch and open a pull request against `main`.

## Pull request checklist

- Explain the problem and why the change is useful.
- Describe the implementation and any important trade-offs.
- List the checks you ran and their results.
- Include screenshots for user-visible interface changes when useful.
- Keep unrelated formatting or refactoring out of the pull request.

## Code and security guidelines

- Follow the conventions already used in the affected frontend or backend module.
- Prefer clear, maintainable changes over unnecessary complexity.
- Never commit `.env` files, credentials, API keys, private user data, or production secrets.
- Do not weaken authentication, authorization, validation, or protected download controls.
- Add or update tests when changing application behavior.

## Areas for contribution

- Frontend usability, accessibility, and responsive behavior.
- Backend reliability, validation, and security.
- Database migrations and data integrity.
- Course content and learning documentation.
- Developer experience, setup instructions, and automated checks.

Thank you for helping make IBRANT better.
