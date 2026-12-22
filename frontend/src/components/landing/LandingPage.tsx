import React, { useRef } from 'react';
import { Activity, ArrowRight, ArrowDown, BellRing, Check, CheckCircle2, MessageCircle, PhoneCall, ShieldCheck } from 'lucide-react';
import './landing.css';

interface Props {
  onOpenDashboard: () => void;
  onStaffLogin: () => void;
}

const features = [
  { icon: BellRing, title: 'Automated Reminders', text: 'Schedule follow-up reminders and let the system handle the reminders automatically.' },
  { icon: MessageCircle, title: 'WhatsApp Confirmations', text: 'Patients can confirm in one tap with “1 - I will visit”.' },
  { icon: CheckCircle2, title: 'Manual Call Avoided', text: 'Self-confirmed patients need no additional staff call.' },
  { icon: PhoneCall, title: 'Staff Callback Desk', text: 'Claim and resolve callback or rescheduling requests in one focused desk.' }
];
const steps = [
  ['Staff logs in', 'Open the hospital workspace.'],
  ['Scheduler runs', 'Use “Run Scheduler Now” to process reminders.'],
  ['Reminder arrives', 'The patient receives a WhatsApp reminder in the simulator.'],
  ['Patient responds', 'Confirm a visit or request a callback or reschedule.'],
  ['Staff follows up', 'Requests appear in the Staff Callback Desk.']
];

function ProductVisual() {
  const visual = useRef<HTMLDivElement>(null);
  const move = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!visual.current || !window.matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)').matches) return;
    const r = e.currentTarget.getBoundingClientRect();
    visual.current.style.setProperty('--px', String((e.clientX-r.left)/r.width-.5));
    visual.current.style.setProperty('--py', String((e.clientY-r.top)/r.height-.5));
  };
  return <div className="fc-visual" onMouseMove={move} onMouseLeave={() => { visual.current?.style.setProperty('--px','0'); visual.current?.style.setProperty('--py','0'); }}>
    <div className="fc-stage" ref={visual}>
      <div className="fc-browser">
        <div className="fc-browserbar"><i/><i/><i/><span>FollowCare</span></div>
        <img className="fc-dashboard-image" src="/followcare-dashboard.jpg" alt="FollowCare Follow-up Overview dashboard" width="1012" height="476"/>
      </div>
      <div className="fc-phone"><div className="fc-notch"/><div className="fc-phone-head"><MessageCircle size={19}/> FollowCare</div>
        <div className="fc-chat"><div>Follow-up reminder</div><div className="fc-reply">1 - I will visit <Check size={13}/></div><div>Visit confirmed</div></div>
      </div>
      <div className="fc-chip fc-chip-one"><Check size={15}/> Manual Call Avoided</div>
      <div className="fc-chip fc-chip-two"><Check size={15}/> Automated Reminders</div>
    </div>
    <span className="fc-visual-caption">Product interface preview</span>
  </div>;
}

export function LandingPage({onOpenDashboard,onStaffLogin}: Props) {
  return <div className="fc-landing">
    <header className="fc-header">
      <a className="fc-brand" href="/" aria-label="FollowCare home"><img className="fc-hospital-logo" src="/alokik-hospital-logo.png" alt="Alokik Hospital"/><span><Activity size={23}/></span>FollowCare</a>
      <div className="fc-header-right"><span>ALOKIK HOSPITAL • UDAIPUR</span><button className="fc-login" onClick={onStaffLogin}>Staff Login <ArrowRight size={16}/></button></div>
    </header>
    <main className="fc-main">
      <section className="fc-hero">
        <div className="fc-hero-copy">
          <div className="fc-eyebrow"><span/> ALOKIK HOSPITAL • UDAIPUR</div>
          <h1>FOLLOWCARE</h1>
          <h2>Beyond the Consultation.</h2>
          <p className="fc-subtitle">Hospital Patient Follow-up Management System</p>
          <p className="fc-description">Automated follow-up reminders, patient confirmations, and a staff callback desk — so hospitals don't have to manage follow-ups manually.</p>
          <div className="fc-actions"><button className="fc-primary" onClick={onOpenDashboard}>Open Dashboard <ArrowRight size={19}/></button>
            <a className="fc-secondary" href="#workflow">See How It Works <ArrowDown size={17}/></a></div>
        </div>
        <ProductVisual/>
      </section>
      <section className="fc-features" aria-label="FollowCare features">
        {features.map(({icon: Icon,title,text},i) => <article className="fc-feature" key={title}><div className="fc-feature-top"><span><Icon size={23}/></span><small>0{i+1}</small></div><h3>{title}</h3><p>{text}</p></article>)}
      </section>
      <section className="fc-workflow" id="workflow">
        <div className="fc-eyebrow"><span/> HOW IT WORKS</div>
        <h2>Login. Schedule. Remind. Confirm.</h2>
        <ol>{steps.map(([title,description],i) => <li key={title}><span>{i+1}</span><h3>{title}</h3><p>{description}</p></li>)}</ol>
        <div className="fc-video-section">
          <div><div className="fc-eyebrow"><span/> PRODUCT WALKTHROUGH</div><h3>See FollowCare in action</h3><p>Watch the dashboard, reminder workflow and callback desk walkthrough.</p></div>
          <video controls playsInline preload="metadata" aria-label="FollowCare working system walkthrough">
            <source src="/followcare-working.mp4" type="video/mp4"/>
            Your browser does not support video playback.
          </video>
        </div>
      </section>
      <section className="fc-solution">
        <div><div className="fc-eyebrow">THE PROBLEM</div><h2>Every day, hospitals make hundreds of calls.</h2><p>Staff call discharged patients and outpatients to ask, “Are you coming for your follow-up with Dr. X?” Many simply confirm or don’t answer, consuming hours of clinical time. Reminders, confirmations, rechecks, and callbacks are managed by hand.</p></div>
        <div><div className="fc-eyebrow"><span/> THE SOLUTION · FOLLOWCARE</div><h2>What if it didn't have to be manual?</h2>
          <ol className="fc-solution-list">
            <li>Automated scheduling identifies upcoming prescribed follow-up dates.</li>
            <li>Minimal reminders are queued in the local simulator with interactive response buttons.</li>
            <li>Patients who self-confirm are marked “Manual Call Avoided”.</li>
            <li>Only callback or rescheduling requests enter the Staff Callback Desk.</li>
          </ol>
          <button className="fc-primary" onClick={onOpenDashboard}>Open Dashboard <ArrowRight size={18}/></button></div>
      </section>
    </main>
    <footer className="fc-footer"><span><ShieldCheck size={17}/> Built for Alokik Hospital, Udaipur • A product by Manas Paliwal</span><button onClick={onOpenDashboard}>Open Dashboard <ArrowRight size={16}/></button></footer>
  </div>;
}

