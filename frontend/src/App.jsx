import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { lazy, Suspense } from 'react'
import ErrorBoundary from './components/ErrorBoundary'
import Layout from './components/Layout'
import { AuthProvider } from './context/AuthContext'

const Home = lazy(() => import('./pages/Home'))
const History = lazy(() => import('./pages/History'))
const AnalysisDetail = lazy(() => import('./pages/AnalysisDetail'))
const Compare = lazy(() => import('./pages/Compare'))
const References = lazy(() => import('./pages/References'))
const Login = lazy(() => import('./pages/Login'))
const Register = lazy(() => import('./pages/Register'))

function PageFallback() {
  return <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-muted)' }}>Loading...</div>
}

export default function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<PageFallback />}>
            <Routes>
              <Route path="/login" element={<Login />} />
              <Route path="/register" element={<Register />} />
              <Route element={<Layout />}>
                <Route path="/" element={<Home />} />
                <Route path="/history" element={<History />} />
                <Route path="/analysis/:id" element={<AnalysisDetail />} />
                <Route path="/compare" element={<Compare />} />
                <Route path="/references" element={<References />} />
              </Route>
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </ErrorBoundary>
  )
}
