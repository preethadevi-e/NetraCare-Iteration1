import { useCallback, useEffect, useState } from 'react'
import api from '../services/api'

const today = () => {
  const date = new Date()
  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000)
  return localDate.toISOString().slice(0, 10)
}

const formatError = (error) => {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (detail?.message) return detail.message
  return 'The request could not be completed'
}

function PatientDashboard({ session }) {
  const [doctors, setDoctors] = useState([])
  const [appointments, setAppointments] = useState([])
  const [slots, setSlots] = useState([])
  const [doctorId, setDoctorId] = useState('')
  const [speciality, setSpeciality] = useState('')
  const [visitType, setVisitType] = useState('NEW')
  const [date, setDate] = useState(today())
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [slotNotice, setSlotNotice] = useState('')

  const loadAppointments = useCallback(() => {
    api.get(`/patients/${session.user_id}/appointments`)
      .then((r) => setAppointments(r.data))
      .catch((e) => setError(formatError(e)))
  }, [session.user_id])

  useEffect(() => {
    api.get('/doctors/').then((r) => {
      setDoctors(r.data)
      if (r.data[0]) {
        setDoctorId(r.data[0].doctor_id)
        setSpeciality(r.data[0].specialities.split(';')[0])
      }
    }).catch((e) => setError(formatError(e)))
    loadAppointments()
  }, [loadAppointments])

  const findSlots = async () => {
    setError(''); setNotice(''); setSlots([]); setSlotNotice('')
    if (!doctorId) return
    try {
      const response = await api.get('/slots', { params: { doctor_id: doctorId, appointment_date: date, visit_type: visitType } })
      setSlots(response.data.available_slots)
      if (response.data.unavailable_reason) {
        setSlotNotice(response.data.unavailable_reason)
      } else if (response.data.available_slots.length === 0) {
        setSlotNotice('No available slots for this doctor and visit type')
      }
    } catch (e) { setError(formatError(e)) }
  }

  const chooseDoctor = (id) => {
    setDoctorId(id)
    const doctor = doctors.find((item) => item.doctor_id === id)
    setSpeciality(doctor ? doctor.specialities.split(';')[0] : '')
    setSlots([])
    setSlotNotice('')
  }

  const book = async (slot) => {
    setError(''); setNotice('')
    try {
      await api.post('/appointments/', {
        patient_id: session.user_id,
        doctor_id: doctorId,
        speciality,
        appointment_date: date,
        start_time: slot.start_time,
        visit_type: visitType,
      })
      setNotice('Appointment booked successfully')
      setSlots([])
      loadAppointments()
    } catch (e) { setError(formatError(e)) }
  }

  const cancel = async (appointment) => {
    setError(''); setNotice('')
    try {
      await api.patch(`/patients/${session.user_id}/appointments/${appointment.appointment_id}/cancel`)
      setNotice('Appointment cancelled')
      loadAppointments()
    } catch (e) { setError(formatError(e)) }
  }

  const chosenDoctor = doctors.find((doctor) => doctor.doctor_id === doctorId)

  return (
    <div className="dashboard-grid">
      <section className="panel booking-panel">
        <div className="panel-heading"><div><p className="eyebrow">Patient portal</p><h2>Book an appointment</h2></div></div>
        <div className="form-grid">
          <label>Doctor<select value={doctorId} onChange={(e) => chooseDoctor(e.target.value)}>
            {doctors.map((doctor) => <option value={doctor.doctor_id} key={doctor.doctor_id}>{doctor.name}</option>)}
          </select></label>
          <label>Speciality<select value={speciality} onChange={(e) => setSpeciality(e.target.value)}>
            {(chosenDoctor?.specialities || '').split(';').filter(Boolean).map((item) => <option value={item} key={item}>{item}</option>)}
          </select></label>
          <label>Date<input type="date" value={date} min={today()} onChange={(e) => { setDate(e.target.value); setSlots([]); setSlotNotice('') }} /></label>
          <label>Visit type<select value={visitType} onChange={(e) => setVisitType(e.target.value)}><option value="NEW">New consultation</option><option value="FOLLOW_UP">Follow-up</option></select></label>
        </div>
        <button className="primary" type="button" onClick={findSlots}>Find available slots</button>
        {slots.length > 0 && <div className="slot-grid">{slots.map((slot) => <button type="button" className="slot" key={slot.start_time} onClick={() => book(slot)}>{slot.start_time.slice(0, 5)}</button>)}</div>}
        {slotNotice && <p className="hint">{slotNotice}</p>}
        {slots.length === 0 && !slotNotice && notice === '' && <p className="hint">Choose a doctor and date to see 10-minute slots.</p>}
      </section>

      <section className="panel appointments-panel">
        <div className="panel-heading"><div><p className="eyebrow">My visits</p><h2>Appointments</h2></div></div>
        {notice && <div className="alert success">{notice}</div>}
        {error && <div className="alert error">{error}</div>}
        <div className="appointment-list">
          {appointments.map((appointment) => (
            <article className="appointment-card" key={appointment.appointment_id}>
              <div><strong>{appointment.speciality}</strong><span>{appointment.appointment_date} · {appointment.start_time.slice(0, 5)}</span></div>
              <div className="card-actions"><span className={`status ${appointment.status.toLowerCase()}`}>{appointment.status}</span>{appointment.status === 'BOOKED' && <button className="text-button danger" onClick={() => cancel(appointment)}>Cancel</button>}</div>
            </article>
          ))}
          {appointments.length === 0 && <p className="empty">No appointments yet.</p>}
        </div>
      </section>
    </div>
  )
}

function StaffDashboard() {
  const [appointments, setAppointments] = useState([])
  const [doctors, setDoctors] = useState([])
  const [patients, setPatients] = useState({ name: '', mobile: '', year_of_birth: 2000 })
  const [booking, setBooking] = useState({ patient_id: '', doctor_id: '', speciality: 'General', appointment_date: today(), start_time: '09:00:00', visit_type: 'NEW' })
  const [slots, setSlots] = useState([])
  const [slotNotice, setSlotNotice] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [filterDate, setFilterDate] = useState('')
  const [filterDoctor, setFilterDoctor] = useState('')

  const loadAppointments = () => api.get('/staff/appointments', { params: { appointment_date: filterDate || undefined, doctor_id: filterDoctor || undefined } }).then((r) => setAppointments(r.data)).catch((e) => setError(formatError(e)))
  useEffect(() => {
    api.get('/doctors/').then((r) => { setDoctors(r.data); setBooking((b) => ({ ...b, doctor_id: r.data[0]?.doctor_id || '' })) }).catch((e) => setError(formatError(e)))
  }, [])

  useEffect(() => {
    api.get('/staff/appointments', { params: { appointment_date: filterDate || undefined, doctor_id: filterDoctor || undefined } })
      .then((r) => setAppointments(r.data))
      .catch((e) => setError(formatError(e)))
  }, [filterDate, filterDoctor])

  const registerPatient = async () => {
    setError(''); setNotice('')
    try {
      const r = await api.post('/staff/patients', patients)
      setBooking((b) => ({ ...b, patient_id: r.data.patient_id }))
      setNotice(`Patient ready: ${r.data.name} (${r.data.patient_id})`)
    } catch (e) { setError(formatError(e)) }
  }

  const findSlots = async () => {
    setError(''); setSlots([]); setSlotNotice('')
    try {
      const r = await api.get('/slots', { params: { doctor_id: booking.doctor_id, appointment_date: booking.appointment_date, visit_type: booking.visit_type } })
      setSlots(r.data.available_slots)
      if (r.data.available_slots.length === 0) {
        setSlotNotice(r.data.unavailable_reason || 'No available slots for this doctor and visit type')
      }
    } catch (e) { setError(formatError(e)) }
  }

  const submitBooking = async (event) => {
    event.preventDefault(); setError(''); setNotice('')
    try {
      await api.post('/staff/appointments', { ...booking, start_time: booking.start_time })
      setNotice('Appointment booked for the patient')
      loadAppointments()
    } catch (e) { setError(formatError(e)) }
  }

  const cancel = async (appointment) => {
    setError('')
    try { await api.patch(`/staff/appointments/${appointment.appointment_id}/cancel`); setNotice('Appointment cancelled'); loadAppointments() } catch (e) { setError(formatError(e)) }
  }

  const selectedDoctor = doctors.find((doctor) => doctor.doctor_id === booking.doctor_id)

  return (
    <div className="dashboard-grid staff-grid">
      <section className="panel">
        <p className="eyebrow">Staff portal</p><h2>Walk-in or staff booking</h2>
        <div className="form-grid">
          <label>Patient name<input value={patients.name} onChange={(e) => setPatients({ ...patients, name: e.target.value })} /></label>
          <label>Mobile<input value={patients.mobile} onChange={(e) => setPatients({ ...patients, mobile: e.target.value })} /></label>
          <label>Year of birth<input type="number" value={patients.year_of_birth} onChange={(e) => setPatients({ ...patients, year_of_birth: Number(e.target.value) })} /></label>
        </div>
        <button className="secondary" type="button" onClick={registerPatient}>Register / find patient</button>
        <form onSubmit={submitBooking} className="staff-booking-form">
          <label>Patient ID<input value={booking.patient_id} onChange={(e) => setBooking({ ...booking, patient_id: e.target.value })} required /></label>
          <div className="form-grid">
            <label>Doctor<select value={booking.doctor_id} onChange={(e) => { const doctor = doctors.find((d) => d.doctor_id === e.target.value); setBooking({ ...booking, doctor_id: e.target.value, speciality: doctor?.specialities.split(';')[0] || '' }) }}>
              {doctors.map((doctor) => <option value={doctor.doctor_id} key={doctor.doctor_id}>{doctor.name}</option>)}
            </select></label>
            <label>Speciality<select value={booking.speciality} onChange={(e) => setBooking({ ...booking, speciality: e.target.value })}>{(selectedDoctor?.specialities || '').split(';').filter(Boolean).map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
            <label>Date<input type="date" min={today()} value={booking.appointment_date} onChange={(e) => setBooking({ ...booking, appointment_date: e.target.value })} /></label>
            <label>Visit type<select value={booking.visit_type} onChange={(e) => setBooking({ ...booking, visit_type: e.target.value })}><option value="NEW">New consultation</option><option value="FOLLOW_UP">Follow-up</option></select></label>
          </div>
          <button className="secondary" type="button" onClick={findSlots}>Find slots</button>
          {slots.length > 0 && <div className="slot-grid">{slots.map((slot) => <button type="button" className={booking.start_time === slot.start_time ? 'slot selected' : 'slot'} key={slot.start_time} onClick={() => setBooking({ ...booking, start_time: slot.start_time })}>{slot.start_time.slice(0, 5)}</button>)}</div>}
          {slotNotice && <p className="hint">{slotNotice}</p>}
          <button className="primary" type="submit">Book appointment</button>
        </form>
      </section>

      <section className="panel appointments-panel">
        <p className="eyebrow">Clinic appointments</p><h2>All appointments</h2>
        {notice && <div className="alert success">{notice}</div>}{error && <div className="alert error">{error}</div>}
        <div className="form-grid staff-filters">
          <label>Filter by day<input type="date" value={filterDate} onChange={(e) => setFilterDate(e.target.value)} /></label>
          <label>Filter by doctor<select value={filterDoctor} onChange={(e) => setFilterDoctor(e.target.value)}><option value="">All doctors</option>{doctors.map((doctor) => <option key={doctor.doctor_id} value={doctor.doctor_id}>{doctor.name}</option>)}</select></label>
        </div>
        <button type="button" className="text-button" onClick={() => { setFilterDate(''); setFilterDoctor('') }}>Clear filters</button>
        <div className="appointment-list">
          {appointments.map((appointment) => <article className="appointment-card" key={appointment.appointment_id}><div><strong>{appointment.speciality}</strong><span>{appointment.appointment_date} · {appointment.start_time.slice(0, 5)}</span><span><b>Patient:</b> {appointment.patient_name || appointment.patient_id} <small>({appointment.patient_id})</small></span><span><b>Doctor:</b> {appointment.doctor_name || appointment.doctor_id}</span></div><div className="card-actions"><span className={`status ${appointment.status.toLowerCase()}`}>{appointment.status}</span>{appointment.status === 'BOOKED' && <button className="text-button danger" onClick={() => cancel(appointment)}>Cancel</button>}</div></article>)}
          {appointments.length === 0 && <p className="empty">No appointments found.</p>}
        </div>
      </section>
    </div>
  )
}

function DoctorDashboard({ session }) {
  const [date, setDate] = useState(today())
  const [schedule, setSchedule] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const loadSchedule = useCallback(() => {
    api.get(`/doctors/${session.user_id}/schedule`, { params: { appointment_date: date } })
      .then((r) => setSchedule(r.data))
      .catch((e) => setError(formatError(e)))
  }, [session.user_id, date])

  useEffect(() => {
    loadSchedule()
  }, [loadSchedule])

  const canCompleteAppointment = (appointment) => {
    if (!appointment?.appointment_date || !appointment?.start_time) return false
    const start = new Date(`${appointment.appointment_date}T${appointment.start_time}`)
    return !Number.isNaN(start.getTime()) && start <= new Date()
  }

  const complete = async (appointment) => {
    if (!canCompleteAppointment(appointment)) {
      setError(`Appointment cannot be completed before ${appointment.appointment_date} ${appointment.start_time.slice(0, 5)}`)
      return
    }
    setError(''); setNotice('')
    try { await api.patch(`/doctors/${session.user_id}/appointments/${appointment.appointment_id}/complete`); setNotice('Visit marked as completed'); loadSchedule() } catch (e) { setError(formatError(e)) }
  }

  return (
    <section className="panel doctor-panel">
      <div className="panel-heading"><div><p className="eyebrow">Doctor portal</p><h2>{session.display_name}'s schedule</h2></div><label>Date<input type="date" value={date} onChange={(e) => setDate(e.target.value)} /></label></div>
      {notice && <div className="alert success">{notice}</div>}{error && <div className="alert error">{error}</div>}
      {schedule && <div className="schedule-table"><div className="schedule-row schedule-header"><span>Time</span><span>Patient</span><span>Visit</span><span>Status</span><span></span></div>{schedule.appointments.map((appointment) => <div className="schedule-row" key={appointment.appointment_id}><span>{appointment.start_time.slice(0, 5)}</span><span>{appointment.patient_name}<small>{appointment.patient_id}</small></span><span>{appointment.speciality}<small>{appointment.visit_type === 'NEW' ? 'New consultation' : 'Follow-up'}</small></span><span className={`status ${appointment.status.toLowerCase()}`}>{appointment.status}</span><span>{appointment.status === 'BOOKED' && <button className="secondary compact" disabled={!canCompleteAppointment(appointment)} title={canCompleteAppointment(appointment) ? 'Mark this visit as completed' : `Available after ${appointment.appointment_date} ${appointment.start_time.slice(0, 5)}`} onClick={() => complete(appointment)}>{canCompleteAppointment(appointment) ? 'Complete' : 'Too early'}</button>}</span></div>)}</div>}
      {schedule?.appointments.length === 0 && <p className="empty">No appointments scheduled for this day.</p>}
    </section>
  )
}

export default function Dashboard({ session, onLogout }) {
  return (
    <div className="app-shell">
      <header className="topbar"><div className="brand"><div className="brand-mark small">NC</div><div><strong>NetraCare</strong><span>Eye Clinic</span></div></div><div className="user-menu"><div><strong>{session.display_name}</strong><span>{session.role}</span></div><button className="text-button" onClick={onLogout}>Log out</button></div></header>
      <main className="dashboard-shell">
        {session.role === 'PATIENT' && <PatientDashboard session={session} />}
        {session.role === 'STAFF' && <StaffDashboard />}
        {session.role === 'DOCTOR' && <DoctorDashboard session={session} />}
      </main>
    </div>
  )
}
