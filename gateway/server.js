
const express = require('express');
const cors = require('cors');
const { createProxyMiddleware } = require('http-proxy-middleware');

const app = express();

const PORT = process.env.PORT || 3001;
const FASTAPI_URL = process.env.FASTAPI_URL || 'http://127.0.0.1:8000';
const FRONTEND_ORIGIN = process.env.FRONTEND_ORIGIN || '*';

app.use(cors({
  origin: FRONTEND_ORIGIN === '*' ? true : FRONTEND_ORIGIN
}));

app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    service: 'express-gateway'
  });
});

app.use('/api', createProxyMiddleware({
  target: FASTAPI_URL,
  changeOrigin: true,
  pathRewrite: {
    '^/api': ''
  }
}));

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Express gateway listening on ${PORT}`);
  console.log(`FastAPI: ${FASTAPI_URL}`);
});
