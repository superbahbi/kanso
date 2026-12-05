# Acme Shop

Acme Shop is a small web store.

## Structure
- src/ has the source code
- src/api/ has the API handlers
- src/ui/ has the React components
- package.json lists dependencies (React 18, Express 4, Prettier 3)

## Style
- Use 2 spaces for indentation.
- Always use semicolons.
- Format with Prettier before committing.

## API rules
- Handlers return `{ error: string }` on failure.
- Never log request bodies.
- See docs/api.md for endpoint details.

## Release
- Releases are tagged from main. Bump the version, tag, and publish.
- The old Jenkins job "shop-release" handles deployment.

## Testing
- Run `npm test` before every commit.
