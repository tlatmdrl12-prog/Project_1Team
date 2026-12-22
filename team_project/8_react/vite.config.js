// Vite 설정 파일
// proxy: 화면(5173번 포트)에서 /api 로 요청하면 Flask 서버(5000번 포트)로 대신 전달해 줍니다.
//        덕분에 Flask 쪽에 CORS 설정을 따로 넣지 않아도 됩니다.
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:5000',
    },
  },
})
