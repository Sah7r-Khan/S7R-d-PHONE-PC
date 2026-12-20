import { createRoot } from 'react-dom/client'
import './styles.css'
import App from './App.jsx'
import Splash from './components/Splash.jsx'
createRoot(document.getElementById('root')).render(<><App /><Splash /></>)
