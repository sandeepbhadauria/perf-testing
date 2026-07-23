# CLAUDE.md — Locust Web UI

## Overview

React/TypeScript single-page app for the Locust web interface. Also published as the `locust-ui` npm package so users can extend/customize it.

## Stack

- **React 18** with function components
- **TypeScript** (strict-ish, `any` is allowed)
- **Redux Toolkit** + RTK Query for state and API
- **MUI (Material UI)** for components and styling
- **ECharts** for charts
- **Vite 8** with SWC for bundling
- **Vitest** + Testing Library + MSW for testing
- **Yarn 4** (packageManager field enforced)
- **Node >= 22.12.0**

## Commands

```bash
yarn install          # install deps
yarn dev              # dev server on port 4000 (opens dev.html)
yarn dev:watch        # watch mode for integration with Python backend
yarn build            # production build -> dist/
yarn build:lib        # library build for npm publishing
yarn test             # run Vitest
yarn lint             # ESLint
yarn format           # Prettier
yarn type-check       # tsc --noEmit
```

## Directory Structure

```
src/
  App.tsx              # Root - renders Auth or Dashboard based on window state
  index.tsx            # Entry point
  lib.tsx              # Public library exports (npm package API)
  HtmlReport.tsx       # Standalone HTML report component
  components/          # Reusable UI components (each in own folder)
  constants/           # App-wide constants
  hooks/               # Custom React hooks
  pages/               # Auth, Dashboard, HtmlReport
  redux/               # Store, slices, API, typed hooks
  styles/              # MUI theme config
  test/                # Test utilities, mocks, setup
  types/               # TypeScript interfaces
  utils/               # Pure utility functions
```

## Conventions

### Components

- Each component gets its own directory: `ComponentName/ComponentName.tsx`
- Tests co-located: `ComponentName/tests/ComponentName.test.tsx`
- Named `function` declarations (not arrow functions) for main exports
- Props interfaces prefixed with `I` (e.g., `ISwarmForm`, `ILayout`)
- JSX props sorted alphabetically (enforced by ESLint)

### Imports

- Path aliases via `tsconfig.json` `paths`: import as `'components/Foo/Foo'` (no `./src/` prefix, no `@/`)
- Import order: externals first (react always first), then internals, alphabetized
- No barrel files pattern observed

### Styling

- **MUI `sx` prop** is the primary styling method
- No styled-components, CSS modules, or separate CSS files
- Theme in `src/styles/theme.ts` — green primary (`#15803d`), supports dark/light mode
- CSS variables used sparingly (e.g., `--footer-height`)

### State Management

- Redux Toolkit with `configureStore`
- Slices: `swarm`, `ui`, `theme`, `notification`, `logViewer`, `url`
- Generic `updateStateWithPayload` helper for simple state updates
- Page-level components use `connect()` HOC with `storeConnector` + `actionCreator`
- Hooks/sub-components use typed `useSelector` and `useAction` from `redux/hooks.ts`

### API Communication

- **REST only** — no WebSocket/Socket.IO
- RTK Query (`createApi` + `fetchBaseQuery`) in `redux/api/swarm.ts`
- Response keys auto-converted snake_case -> camelCase via `transformResponse: camelCaseKeys`
- Request bodies converted camelCase -> snake_case via `snakeCaseKeys`
- Polling via `useInterval` hook (every 2s when swarm is running)
- Initial state injected by Python backend as `window.templateArgs`
- Base URL from `window.baseUrl`

### Testing

- **Vitest** with jsdom environment
- Custom `renderWithProvider` utility wraps components in Redux Provider with optional `preloadedState`
- API mocking via MSW v2: `setupServer` with `http.get`/`http.post` handlers
- Pattern: `beforeAll(server.listen)`, `afterEach(server.resetHandlers)`, `afterAll(server.close)`
- Assertions via `@testing-library/react` (`getByText`, `getByLabelText`, etc.)
- No snapshot tests — tests assert behavior/DOM content directly

### Code Style

- **Prettier**: single quotes, JSX single quotes, no parens on single arrow params, trailing commas, print width 100
- **ESLint**: `no-console: error`, alphabetical JSX props, `unused-imports` plugin
- `@typescript-eslint/no-explicit-any: off` (any is permitted)

## Build Targets

| Target | Config | Output | Purpose |
|--------|--------|--------|---------|
| UI | `vite.config.ts` | `dist/` | Main web app (index.html + auth.html) |
| Library | `vite.lib.config.ts` | npm package | Extending Locust UI externally |
| Report | `vite.report.config.ts` | single HTML file | Standalone test report |

## Public API (Library)

The `lib.tsx` exports components, hooks, and store for external use. Be mindful that many components/hooks are part of the public npm API — breaking changes affect downstream users.
