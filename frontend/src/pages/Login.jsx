import { useEffect, useState } from 'react'
import api from '../services/api'

export default function Login({ onLogin }) {
  const [role, setRole] = useState('PATIENT')
  const [doctors, setDoctors] = useState([])
  const [form, setForm] = useState({ name: 'Asha Verma', mobile: '9000000001', doctor_id: '', staff_name: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api.get('/login/doctors').then((response) => {
      setDoctors(response.data)
      if (response.data[0]) setForm((current) => ({ ...current, doctor_id: response.data[0].doctor_id }))
    }).catch(() => setError('Could not load doctors. Make sure the API is running.'))
  }, [])

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      let response
      if (role === 'PATIENT') {
        response = await api.post('/login/patient', { name: form.name, mobile: form.mobile, year_of_birth: 2000 })
      } else if (role === 'DOCTOR') {
        response = await api.post('/login/doctor', { doctor_id: form.doctor_id })
      } else {
        response = await api.post('/login/staff', { name: form.staff_name })
      }
      onLogin(response.data)
    } catch (requestError) {
      setError(requestError.response?.data?.detail?.message || requestError.response?.data?.detail || 'Login failed')
    } finally {
      setLoading(false)
    }
  }

  const update = (field) => (event) => setForm((current) => ({ ...current, [field]: event.target.value }))

  return (
    <main className="login-shell">
      <section className="login-card">
        <div className="brand-mark">NC</div>
        <p className="eyebrow">NetraCare Eye Clinic</p>
        <h1>Welcome back</h1>
        <p className="muted">Choose a role and continue to the clinic portal.</p>

        <div className="role-tabs" aria-label="Login role">
          {['PATIENT', 'STAFF', 'DOCTOR'].map((item) => (
            <button
              type="button"
              key={item}
              className={role === item ? 'active' : ''}
              onClick={() => { setRole(item); setError('') }}
            >
              {item.charAt(0) + item.slice(1).toLowerCase()}
            </button>
          ))}
        </div>

        <form onSubmit={submit}>
          {role === 'PATIENT' && (
            <>
              <label>Name<input value={form.name} onChange={update('name')} required /></label>
              <label>Mobile number<input value={form.mobile} onChange={update('mobile')} inputMode="tel" required /></label>
            </>
          )}
          {role === 'DOCTOR' && (
            <label>Doctor<select value={form.doctor_id} onChange={update('doctor_id')}>
              {doctors.map((doctor) => <option value={doctor.doctor_id} key={doctor.doctor_id}>{doctor.name}</option>)}
            </select></label>
          )}
          {role === 'STAFF' && (
            <label>Staff name<input value={form.staff_name} onChange={update('staff_name')} placeholder="Enter staff name" required /></label>
          )}
          {error && <div className="alert error">{error}</div>}
          <button className="primary" type="submit" disabled={loading}>{loading ? 'Signing in…' : `Continue as ${role.charAt(0) + role.slice(1).toLowerCase()}`}</button>
        </form>
      </section>
    </main>
  )
}
