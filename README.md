# IBRANT

**Learn. Create. Launch.**

IBRANT is a technology education and digital marketplace platform built to connect practical learning with real software projects. It brings structured programming education and digital products together in one place.

- Explore practical technology courses and learning resources.
- Learn through project-oriented material.
- Discover digital products, descriptions, and demonstrations.
- Access purchased digital resources through protected download flows.
- Manage accounts, products, and orders through platform functionality.

## Platform architecture

IBRANT uses a separated frontend and backend architecture.

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 15, React 19, TypeScript |
| Styling and UI | Tailwind CSS, Motion, Lucide React |
| Backend | Python, FastAPI, Uvicorn |
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy, Alembic |
| Validation | Pydantic |
| Authentication | JWT, Argon2id |

```text
IBRANT
  |
  +-- Frontend: Next.js, React, TypeScript
  |
  +-- Backend: FastAPI, Python
          |
          +-- SQLAlchemy / Alembic
          |
          +-- PostgreSQL
```

## Repository structure

```text
ibrant/
├── backend/             # FastAPI application and backend services
├── frontend/            # Next.js web application
├── course-content/      # Course learning content
├── documentation/       # Project documentation
├── scripts/             # Development and maintenance scripts
├── tools/               # Project utilities
├── DEPLOYMENT.md        # Deployment instructions
├── docker-compose.yml   # Reserved for future local services
└── README.md
```

This is a high-level overview; individual modules may evolve as the platform develops.

## Getting started

### Requirements

- Node.js (use the version supported by the frontend project)
- Python 3.12+
- PostgreSQL
- Git

### Clone the repository

```bash
git clone https://github.com/ibrahim-talib-ds/ibrant.git
cd ibrant
```

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Configure the backend environment using the project's environment example. Set the database connection and required application secrets before starting the API.

```bash
uvicorn app.main:app --reload
```

The API normally runs at `http://127.0.0.1:8000`. Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The development server normally runs at `http://localhost:3000`. Configure the frontend API URL using the frontend environment example when connecting it to the backend.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for the current Docker build process, environment configuration, database migrations, and persistent file-storage requirements.

## Security

The backend includes security-oriented mechanisms such as:

- Argon2id password hashing.
- JWT-based authentication and token handling.
- Protected API endpoints.
- Expiring, token-protected download access.
- File path traversal protection.

Keep environment files, API keys, database credentials, and signing secrets out of version control.

## Development focus

IBRANT is under active development. Current engineering priorities include maintainable architecture, secure backend operations, responsive interfaces, reliable database workflows, and practical end-to-end learning experiences.

## Project information

- **Project:** IBRANT
- **Category:** Technology Education and Digital Marketplace
- **Repository:** [ibrahim-talib-ds/ibrant](https://github.com/ibrahim-talib-ds/ibrant)
- **Live preview:** [ibrant.vercel.app](https://ibrant.vercel.app)
- **Status:** Active development

---

**Ibrahim Talib**  
Software Developer | Data Science

*Learn. Create. Launch.*
