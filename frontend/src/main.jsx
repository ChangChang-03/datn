import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';

import './index.css';

import App from './App.jsx';
import { AuthProvider } from './context/AuthContext.jsx';
import { ToastProvider } from './context/ToastContext.jsx';
import { ConfirmProvider } from './context/ConfirmContext.jsx';
import { CatalogSyncProvider } from './context/CatalogSyncContext.jsx';

// Điểm khởi động React: bọc ứng dụng bằng Router (điều hướng), AuthProvider (đăng nhập),
// ToastProvider (thông báo), ConfirmProvider (hộp thoại xác nhận đẹp, thay window.confirm)
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <AuthProvider>
        <ToastProvider>
          <ConfirmProvider>
            <CatalogSyncProvider><App /></CatalogSyncProvider>
          </ConfirmProvider>
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
);
