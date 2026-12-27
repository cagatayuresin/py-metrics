import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Suspense } from 'react'
import ErrorBoundary from './components/ErrorBoundary'
import Layout from './components/Layout'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import lazyWithRetry from './lazyWithRetry'

const Home = lazyWithRetry(() => import('./pages/Home'))
const History = lazyWithRetry(() => import('./pages/History'))
const Processes = lazyWithRetry(() => import('./pages/Processes'))
const AnalysisDetail = lazyWithRetry(() => import('./pages/AnalysisDetail'))
const Compare = lazyWithRetry(() => import('./pages/Compare'))
const References = lazyWithRetry(() => import('./pages/References'))
const Login = lazyWithRetry(() => import('./pages/Login'))
const Register = lazyWithRetry(() => import('./pages/Register'))

function PageFallback() {
  return <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-muted)' }}>Loading...</div>
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <ToastProvider>
        <BrowserRouter>
          <Suspense fallback={<PageFallback />}>
            <Routes>
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route element={<Layout />}>
                <Route path="/" element={<Home />} />
                <Route path="/processes" element={<Processes />} />
                <Route path="/history" element={<History />} />
                <Route path="/analysis/:id" element={<AnalysisDetail />} />
                <Route path="/compare" element={<Compare />} />
                <Route path="/references" element={<References />} />
              </Route>
            </Routes>
          </Suspense>
        </BrowserRouter>
        </ToastProvider>
      </AuthProvider>
    </ErrorBoundary>
  )
}
