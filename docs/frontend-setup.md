# Frontend Setup & Running Locally

1. Copy the environment template:
   ```powershell
   Copy-Item frontend\.env.example frontend\.env.local
   ```
2. Install dependencies:
   ```powershell
   cd frontend
   npm install
   ```
3. Run development or production server (bound to `127.0.0.1:3000`):
   ```powershell
   npm run dev
   # or
   npm run build && npm run start
   ```
4. Run frontend checks:
   ```powershell
   npm run typecheck
   npm run test
   ```
