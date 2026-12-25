/** @type {import('next').NextConfig} */
const config = (phase) => phase === 'phase-development-server'
  ? { async rewrites() { return [{ source: '/api/:path*', destination: 'http://127.0.0.1:8080/api/:path*' }]; } }
  : { output: 'export', trailingSlash: true, images: { unoptimized: true } };
export default config;
