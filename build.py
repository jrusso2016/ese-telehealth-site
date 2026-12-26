#!/usr/bin/env python3
"""Build the new esetelehealth.com (static site, served by a Cloudflare Worker).

Blend 2 was picked for all three ESE sites on Dec 23 2026 (before that: Look 1, Schoolhouse).
LIVE_LOOK below decides which look is built into site/. The earlier looks stay in this file.

Writes site/ (what the Worker serves): every page in PAGES (English + Spanish twins under es/),
404.html, site.css, assets, sitemap.xml, robots.txt, llms.txt, _headers and _redirects.
Links between pages are relative (clean_links), so the site works at any address.

Every word and number comes from the live esetelehealth.com (read Dec 11 2026)
or project facts John confirmed. Change wording in CONTENT below, then run:
  python3 build.py
"""
import html
import re
import shutil
from pathlib import Path

from patient_faq import PATIENT_FAQ, STAFF_NOTES
from patient_faq_es import PATIENT_FAQ_ES

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "source"
OUT = ROOT / "site"

E = html.escape

# ---------------------------------------------------------------- content
# Outside links. Forms are NOT linked out any more: every form has its own page on this site (FORMS below)
# with a JotForm placeholder until John pastes the styled HIPAA embed. ESE Mental Health links go to its
# main hub (www.esementalhealth.com), the same address before and after its move to Cloudflare.
L = {
    "portal": "https://eseschoolsga.prognocis.com/prognocis/esenetworksllcClinicIndex.html",
    "video": "https://www.youtube.com/watch?v=bL561EdvqCg",
    "schoolvideo": "https://www.youtube.com/watch?v=ACyzZp3I-cA",
    "mh": "https://www.esementalhealth.com/",
    "mh_es": "https://www.esementalhealth.com/es/",
}
# Internal pages (written as paths from the site root; clean_links() turns them into relative links).
P = {
    "start": "start.html", "forms": "forms/index.html", "visit": "forms/visit/index.html",
    "employee": "forms/employee/index.html", "otherforms": "forms/medical-forms/index.html",
    "supportform": "forms/support-request/index.html", "quickpay": "forms/quick-pay/index.html",
    "demo": "request-a-demo/index.html", "about": "about-us/index.html", "contact": "contact/index.html",
    "es_visit": "es/forms/visit/index.html",
}
# Form pages. "live" = the JotForm the old WordPress site used, kept ONLY as a reference in the HTML comment
# inside each placeholder (no form answers or patient details are ever stored here).
FORMS = {
    "visit": {"live": "251674174157158", "live_es": "202304981977160",
              "en": ("Medical visit registration", "Start a medical visit", "New patients and returning patients: fill out this form to consent for treatment. Our team calls you back, usually in under 10 minutes."),
              "es": ("Registro para una consulta médica", "Empiece una consulta médica", "Pacientes nuevos y pacientes que regresan: complete este formulario para dar su consentimiento para el tratamiento. Nuestro equipo lo llamará, por lo general en menos de 10 minutos.")},
    "employee": {"live": "210425363088150",
                 "en": ("Door Controls USA employee registration", "Door Controls USA employees", "Employee registration for a medical visit through your workplace telehealth benefit."),
                 "es": ("Registro de empleados de Door Controls USA", "Empleados de Door Controls USA", "Registro de empleados para una consulta médica con el beneficio de telesalud de su trabajo.")},
    "otherforms": {"live": "260145631396154",
                   "en": ("Other medical forms", "Other medical forms", "Forms our staff asked you to fill out."),
                   "es": ("Otros formularios médicos", "Otros formularios médicos", "Formularios que nuestro personal le pidió llenar.")},
    "supportform": {"live": "233515703436049",
                    "en": ("Support request", "Ask for help", "Questions about a visit, your technology, insurance or a bill. Tell us what you need and our team will get back to you."),
                    "es": ("Solicitud de ayuda", "Pida ayuda", "Preguntas sobre una consulta, su tecnología, su seguro o una factura. Díganos qué necesita y nuestro equipo le responderá.")},
    "quickpay": {"live": "242533066757057",
                 "en": ("Quick Pay", "Pay a bill", "Pay your ESE Telehealth bill online in a couple of minutes."),
                 "es": ("Quick Pay (pagar una factura)", "Pague una factura", "Pague su factura de ESE Telehealth en línea en un par de minutos.")},
    "demo": {"live": "", "ref": "HubSpot meetings link used on the old site: https://meetings.hubspot.com/bcoty",
             "en": ("Demo and meeting request", "Request a demo", "Schools and businesses: tell us about your team and we will set up a time to show you how ESE Telehealth works."),
             "es": ("Solicitud de demostración o reunión", "Solicite una demostración", "Escuelas y empresas: cuéntenos sobre su equipo y programaremos una reunión para mostrarle cómo funciona ESE Telehealth.")},
    "contact": {"live": "", "ref": "No contact form on the old site; the support request form (233515703436049) is the closest.",
                "en": ("Contact form", "Send us a message", "General questions for ESE Telehealth."),
                "es": ("Formulario de contacto", "Envíenos un mensaje", "Preguntas generales para ESE Telehealth.")},
}
# Approved privacy line (leadership, Dec 20 2026): use it wherever HIPAA or FERPA is mentioned.
PRIVACY = "We follow HIPAA for all health information and protect any student education records shared by schools in line with FERPA."
PRIVACY_ES = "Cumplimos con HIPAA para toda la información de salud y protegemos los expedientes educativos que comparten las escuelas de acuerdo con FERPA."
PHONE = "866-687-5534"          # top bar: questions and support
PHONE_VISIT = "877-755-2212"    # support and visit questions (office hours below); also the Support page
FAX = "855-674-1837"
EMAIL = "info@esetelehealth.com"
# Office hours (leadership, Dec 20 2026): footer, FAQ and the MedicalClinic code (openingHoursSpecification).
HOURS = "Monday–Friday, 8:00 a.m.–5:00 p.m. Eastern"
HOURS_ES = "lunes a viernes, de 8:00 a. m. a 5:00 p. m., hora del Este"   # no parentheses: it is often shown inside them
OFFICE = ("1539 Old Valdosta Road", "Ray City", "GA", "31645")   # office
MAIL = ("1523 Old Valdosta Road", "Ray City", "GA", "31645")     # mailing address
TAGLINE = "Simple, affordable, accessible telehealth in Georgia."

STEPS = [
    ("Fill out our form", "Complete our online forms to consent for treatment. Spanish forms are available."),
    ("Get a call in under 10 minutes", "Our team reaches out to schedule your visit. Sick visits are typically within 2 hours of that first call. Most therapy and medication appointments can be scheduled within 24 to 48 hours."),
    ("Attend your telehealth visit", "Meet one of our professionals by video for a diagnosis and a treatment plan."),
    ("Receive your treatment plan", "Rest easy knowing your prescription goes to the local pharmacy of your choice."),
]

SERVICES = [
    ("steth", "Family Practice", "Feeling a bit under the weather? A U.S. board-certified nurse practitioner will see you 1-on-1 and prescribe medication as needed.", "care.html#acute", "Learn about family practice"),
    ("leaf", "Wellness & Prevention", "Stay healthy with routine, proactive health and wellness checkups.", "care.html#family", "Learn about checkups"),
    ("chat", "Mental Health", "Life can sometimes feel out of control. Get help by talking to someone from wherever you're most comfortable.", L["mh"]),
]

TREATS = ["Rashes", "Flu", "Strep throat", "Seasonal allergies", "Fever, aches and pains", "Unexpected weight loss or gain", "Minor injuries"]

PRICES = [
    ("$65", "First visit", "Flat rate for new patients."),
    ("$45", "Every visit after", "Flat rate, no surprises."),
    ("Copay", "With insurance", "We work with most major insurance plans. Pay your copay and ESE Telehealth bills your insurance. Anything insurance doesn't pay is billed to you."),
]

QUOTES = [
    ("ESE Telehealth has made a significant difference in the overall wellbeing of our students and employees. The ease of access has been a tremendous resource for our community.",
     "Kristie L. Brooks, Ed.D.", "Superintendent, Chattahoochee County School District"),
    ("We have implemented this type of solution and have seen tremendous results. Telehealth allows for confidential sessions with qualified counselors without the need to leave campus.",
     "Otho B. Tucker, Ph.D.", "CEO, Lake Oconee Academy"),
    ("The ESE team is professional on every level, conscientious and very responsive to our needs. They are the best in the area of customer service, and it is my pleasure to recommend ESE Networks without reservation.",
     "Regina F. Smith", "Rural Health Network Development Director"),
]

# The 4 old blog posts still live only on WordPress, so the home page no longer links to them (Dec 21 2026);
# their old addresses redirect to /schools or /business. Move them onto this site later, or drop this list.
NEWS = [
    ("School telehealth", "Lake Oconee Academy's Partnership with ESE Telehealth Sees Positive Results", "January 21, 2022", "https://esetelehealth.com/lake-oconee-academys-partnership-with-ese-telehealth-sees-positive-results/"),
    ("School telehealth", "8 Ways School-Based Telemedicine Helps Kids", "October 20, 2021", "https://esetelehealth.com/8-ways-school-based-telemedicine-helps-kids/"),
    ("School telehealth", "Dooly County High School Uses Telehealth to Maximize Time Students Spend in School", "September 16, 2021", "https://esetelehealth.com/dooly-county-high-school-uses-telehealth-to-maximize-time-students-spend-in-school/"),
    ("Telehealth for business", "The Ultimate Guide to Using Telehealth in Georgia", "September 13, 2021", "https://esetelehealth.com/ultimate-guide-to-using-telehealth-in-georgia/"),
]

SCHOOL_FEATURES = [
    ("kit", "Cutting-edge equipment", "An all-in-one unit with remote health monitoring devices: heart rate, blood pressure and oxygen level monitors, otoscope, stethoscope and more."),
    ("glove", "White-glove installation", "ESE Telehealth provides all equipment, installs it, trains your staff and gives 24/7 tech support after delivery."),
    ("video", "Virtual visits", "Secure two-way video and remote health monitoring give your school live access to a nurse practitioner."),
    ("file", "Electronic health record", "Student health records are created electronically and move with the student through grade levels or to other participating districts."),
    ("bell", "Electronic notifications", "Parents are notified when their child is treated, about prescriptions and about follow-ups, and can speak with a nurse after school hours."),
]

PERIPHERALS = ["Otoscope", "Dermascope", "Stethoscope", "Blood pressure monitor", "Scales", "Thermometer", "Pulse oximeter"]

BIZ_FEATURES = [
    ("piggy", "Healthcare savings", "Reduce healthcare costs for employers and employees. No insurance claims. No deductibles."),
    ("chart", "Increased productivity", "Fewer trips to the doctor and fewer sick days, with healthier, more productive employees."),
    ("puzzle", "Flexible plans", "Unlike other telehealth providers, ESE Telehealth builds a custom plan to fit your unique needs."),
    ("kit", "Onsite support", "We install peripherals onsite to help diagnose patients more thoroughly, and give your team the tech support to manage them."),
    ("bell", "Electronic notifications", "Patients are notified when a visit is scheduled, about prescriptions and about follow-ups, and can speak with a nurse after work hours."),
]

FAQ_GENERAL = [
    ("What is telehealth?", "Telehealth uses computer technology, software, medical cameras and telecommunications so providers can evaluate, diagnose, examine and treat patients remotely."),
    ("Why is telehealth used?", "Work schedules, living in a rural area and lack of transportation make it hard to get medical care. Telehealth removes those roadblocks and cuts travel to appointments, so patients get care faster. It is also inexpensive, fast and flexible."),
    ("How do I enroll in ESE Telehealth?", "Choose Patient Portal at the top of the page to sign up. Follow the instructions to enroll and sign the consent forms."),
    ("Who actually sees the patient?", "Board-certified nurse practitioners, supervised by physicians and governed by state medical board approved protocols. When a situation requires it, one of our medical doctors can be available."),
    ("How much does it cost?", "Two options: a flat rate of $65 for new patients and $45 after that, or give us your private insurance, pay your copay, and ESE Telehealth bills the insurance. Anything insurance doesn't pay is billed to the patient."),
    ("Can I pay with a Health Savings Account?", "Not directly yet; we are working with several private payors to set this up. In most cases, once the claim is paid in full, your HSA can reimburse you for the visit."),
    ("What will I need for my virtual visit?", "A web camera, a microphone and internet access. You can also join from a phone or tablet."),
    ("Are medical records needed at the time of the visit?", "Yes. Your medical history, including previous illnesses and current medications, must be given to the provider at the time of the visit. If another provider referred you, we send them a copy of the visit record."),
    ("If I have a question about a visit, who do I call?", f"Call ESE Telehealth at {PHONE_VISIT}, {HOURS}. Nurse practitioners work on a rotation and can't be reached directly, but the nurse practitioner on rotation can pull up the case note and go over the diagnosis with you."),
    ("Is the video visit recorded?", "No. The State Medical Board doesn't require it. In a school, a nurse or assistant is with the patient for the whole visit."),
    ("Can the provider prescribe medication?", "Yes. Providers can't prescribe controlled substances or dangerous drugs based only on an electronic visit."),
    ("How do I update my medical history?", "Update it online as often as needed, including new medications, allergies and diagnoses, just as you would for any doctor's office."),
    ("How are medical records kept secure?", "Our electronic medical record software is HIPAA compliant and password protected at all times. Only HIPAA-certified people with access can open records. " + PRIVACY),
    ("How is telehealth better than going to the office?", "You can be seen right away instead of driving to an office without an appointment. You aren't exposed to other illnesses or spreading your own. In many cases it also costs less."),
    ("Is an annual in-person exam required?", "Your telehealth provider must make diligent efforts to have you examined in person by a Georgia-licensed physician, PA or APRN at least once a year. We recommend every patient follow up with their primary care physician and any specialists as medically necessary."),
    ("How is follow-up care handled?", "If you aren't feeling better within a few days, we recommend a follow-up visit with the nurse practitioner or your primary care physician."),
]

FAQ_SCHOOL = [
    ("Who decides if a student needs a telehealth visit?", "The school nurse or medical assistant does a brief triage to see if the student qualifies for a visit under ESE and school approved protocols."),
    ("How will I know if my child is seen at school?", "Before any visit, the school nurse contacts the parent or legal guardian for verbal consent. The patient portal is open 24/7 to review the diagnosis and the full case note."),
    ("Can a parent be there for the visit?", "Yes. The nurse notifies you first, and you choose: pick your child up and see your primary care physician, join the telehealth visit, or let the nurse go ahead without you."),
    ("Are prescriptions given at school?", "No. Prescriptions go to the local pharmacy in your child's profile, ready for pickup."),
    ("Does a student need an appointment?", "No. The school nurse is available during school hours and our nurse practitioners can be reached almost immediately."),
    ("Can a parent bring a sick student to school to be seen?", "That is up to each school district. Where the district allows it, ESE Telehealth will see them."),
    ("What are peripherals, and how are they used?", "Peripherals are medical devices in participating schools: " + ", ".join(p.lower() for p in PERIPHERALS) + ". Over video, the nurse practitioner guides the school nurse or assistant in using them to examine the student, just like in a doctor's office."),
]


HOME_FAQ = FAQ_GENERAL[3:7] + FAQ_SCHOOL[1:3]                  # shown on the home page (and in its FAQ code)
SUPPORT_FAQ = [FAQ_GENERAL[4], FAQ_GENERAL[5], FAQ_GENERAL[8]]   # Support & Pay page


# ---------------------------------------------------------------- Spanish (es/index.html)
# Same facts as the English pages above, in Spanish. One page with everything a patient needs:
# how it works, services, prices, where to start, payment and the common questions.
# Change a fact in English and here together. A bilingual staff member should read it before launch.
TAGLINE_ES = "Telesalud sencilla, económica y accesible en Georgia."
STEPS_ES = [
    ("Llene nuestro formulario", "Complete nuestros formularios en línea para dar su consentimiento para el tratamiento. Los formularios están disponibles en español."),
    ("Reciba una llamada en menos de 10 minutos", "Nuestro equipo se comunica con usted para programar su consulta. Las consultas por enfermedad suelen ser dentro de las 2 horas siguientes a esa primera llamada. La mayoría de las citas de terapia y de medicamentos se pueden programar en un plazo de 24 a 48 horas."),
    ("Asista a su consulta por video", "Reúnase por video con uno de nuestros profesionales para recibir un diagnóstico y un plan de tratamiento."),
    ("Reciba su plan de tratamiento", "Quédese tranquilo: su receta se envía a la farmacia local que usted elija."),
]
SERVICES_ES = [
    ("steth", "Medicina familiar", "¿Se siente un poco mal? Una enfermera practicante certificada en EE. UU. lo atenderá de forma individual y le recetará medicamentos si es necesario."),
    ("leaf", "Bienestar y prevención", "Manténgase sano con chequeos de salud y bienestar de rutina y preventivos."),
    ("chat", "Salud mental", "A veces la vida se siente fuera de control. Reciba ayuda hablando con alguien desde donde se sienta más cómodo, con ESE Mental Health."),
]
TREATS_ES = ["Sarpullidos", "Gripe", "Infección de garganta por estreptococo", "Alergias de temporada", "Fiebre, dolores y molestias", "Pérdida o aumento de peso inesperado", "Lesiones menores"]
PRICES_ES = [
    ("$65", "Primera consulta", "Tarifa fija para pacientes nuevos."),
    ("$45", "Cada consulta después", "Tarifa fija, sin sorpresas."),
    ("Copago", "Con seguro", "Trabajamos con la mayoría de los planes de seguro principales. Pague su copago y ESE Telehealth le factura a su seguro. Lo que el seguro no pague se le factura a usted."),
]
FAQ_ES = [
    ("¿Qué es la telesalud?", "La telesalud usa computadoras, programas, cámaras médicas y telecomunicaciones para que los proveedores puedan evaluar, diagnosticar, examinar y tratar a los pacientes a distancia."),
    ("¿Cómo me inscribo en ESE Telehealth?", "Elija Portal del paciente en la parte superior de la página para registrarse. Siga las instrucciones para inscribirse y firmar los formularios de consentimiento. También puede completar los formularios en español y nuestro equipo lo llamará."),
    ("¿Quién atiende al paciente?", "Enfermeras practicantes certificadas, supervisadas por médicos y regidas por protocolos aprobados por la junta médica del estado. Cuando la situación lo requiere, uno de nuestros médicos puede estar disponible."),
    ("¿Cuánto cuesta?", "Hay dos opciones: una tarifa fija de $65 para pacientes nuevos y $45 después, o nos da los datos de su seguro privado, paga su copago y ESE Telehealth le factura al seguro. Lo que el seguro no pague se le factura al paciente."),
    ("¿Hay ayuda con los copagos?", f"Sí. ESE tiene un programa de ayuda con los copagos que reduce lo que pagan de su bolsillo los pacientes que califican. Llame al {PHONE_VISIT} para preguntar."),
    ("¿Puedo pagar con una cuenta de ahorros para la salud (HSA)?", "Todavía no directamente; estamos trabajando con varias aseguradoras privadas para hacerlo posible. En la mayoría de los casos, cuando el reclamo se paga por completo, su HSA puede reembolsarle la consulta."),
    ("¿Qué necesito para mi consulta virtual?", "Una cámara web, un micrófono y acceso a internet. También puede conectarse desde un teléfono o una tableta."),
    ("¿Se necesitan registros médicos en el momento de la consulta?", "Sí. Debe darle al proveedor su historial médico, incluidas enfermedades anteriores y medicamentos actuales, en el momento de la consulta. Si otro proveedor lo refirió, le enviamos una copia del registro de la consulta."),
    ("Si tengo una pregunta sobre una consulta, ¿a quién llamo?", f"Llame a ESE Telehealth al {PHONE_VISIT}, {HOURS_ES}. Las enfermeras practicantes trabajan por turnos y no se les puede llamar directamente, pero la enfermera practicante de turno puede revisar la nota del caso y explicarle el diagnóstico."),
    ("¿Se graba la consulta por video?", "No. La Junta Médica del Estado no lo exige. En una escuela, una enfermera o un asistente acompaña al paciente durante toda la consulta."),
    ("¿El proveedor puede recetar medicamentos?", "Sí, cuando sea clínicamente apropiado y la ley lo permita."),
    ("¿Cómo se mantienen seguros los registros médicos?", "Nuestro programa de registros médicos electrónicos cumple con HIPAA y está protegido con contraseña en todo momento. Solo las personas certificadas en HIPAA que tienen acceso pueden abrir los registros. " + PRIVACY_ES),
    ("¿Cómo se hace el seguimiento?", "Si no se siente mejor en unos días, le recomendamos una consulta de seguimiento con la enfermera practicante o con su médico de atención primaria."),
    ("¿Cómo sabré si atendieron a mi hijo o hija en la escuela?", "Antes de cualquier consulta, la enfermera escolar se comunica con el padre, la madre o el tutor legal para obtener su consentimiento verbal. El portal del paciente está disponible las 24 horas para revisar el diagnóstico y la nota completa del caso."),
    ("¿Se entregan recetas en la escuela?", "No. Las recetas se envían a la farmacia local que aparece en el perfil de su hijo o hija, listas para recogerlas."),
]

# ---------------------------------------------------------------- icons
ICON = {
    "steth": '<path d="M6 3v6a5 5 0 0 0 10 0V3"/><path d="M11 14v2a5 5 0 0 0 10 0v-3"/><circle cx="21" cy="11" r="2"/>',
    "leaf": '<path d="M5 21c0-9 6-15 16-16-1 10-7 16-16 16Z"/><path d="M5 21 14 12"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4Z"/><path d="M8 10h8M8 13h5"/>',
    "kit": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V4h6v3M12 11v5M9.5 13.5h5"/>',
    "glove": '<path d="M12 3 4 7v5c0 5 3.5 8 8 9 4.5-1 8-4 8-9V7Z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "video": '<rect x="2" y="6" width="14" height="12" rx="2"/><path d="m16 10 6-3v10l-6-3"/>',
    "file": '<path d="M6 2h9l5 5v15H6Z"/><path d="M14 2v6h6M9 13h8M9 17h6"/>',
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4Z"/><path d="M10 21h4"/>',
    "piggy": '<path d="M4 11a7 6 0 0 1 13-3h3v4l-2 1v3h-3v2h-3v-2H9v2H6v-3a6 6 0 0 1-2-4Z"/><circle cx="15" cy="10" r=".6"/>',
    "chart": '<path d="M3 21h18"/><rect x="5" y="12" width="3" height="7"/><rect x="10.5" y="8" width="3" height="11"/><rect x="16" y="4" width="3" height="15"/>',
    "puzzle": '<path d="M4 8h4a2 2 0 1 1 4 0h4v4a2 2 0 1 1 0 4v4H4v-4a2 2 0 1 0 0-4Z"/>',
    "phone": '<path d="M5 3h4l2 5-3 2a11 11 0 0 0 6 6l2-3 5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2Z"/>',
    "shield": '<path d="M12 3 4 7v5c0 5 3.5 8 8 9 4.5-1 8-4 8-9V7Z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/>',
    "card": '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M6 15h4"/>',
    "school": '<path d="M3 21h18M5 21V10l7-5 7 5v11"/><path d="M10 21v-5h4v5M12 5V2l3 1"/>',
    "brief": '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V4h6v3M3 13h18"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "fax": '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="9" rx="2"/><path d="M7 14h10v7H7Z"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "play": '<path d="M8 5v14l11-7Z"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    "pill": '<rect x="2.5" y="8" width="19" height="8" rx="4" transform="rotate(-35 12 12)"/><path d="m9 9 6 6"/>',
}


def icon(name, cls="ic"):
    if name == "arrow" and not LOOKS[LIVE_LOOK].get("arrows", True):
        return ""
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON[name]}</svg>')


def ext(url):
    return url.startswith("http")


def a(url, text, cls="", ico=None):
    t = ' target="_blank" rel="noopener"' if ext(url) else ""
    c = f' class="{cls}"' if cls else ""
    i = icon(ico) if ico else ""
    return f'<a href="{E(url)}"{c}{t}>{E(text)}{i}</a>'


def ed(key, label, kind=""):
    """Marks a part office staff may change on the ESE dashboard (Websites → Edit). The Worker (src/worker.js) fills in
    approved changes as the page is served; the wording here stays the default."""
    return f' data-ese-edit="{key}" data-ese-label="{E(label)}"' + (f' data-ese-kind="{kind}"' if kind else "")


def hours_span(lang="en"):
    """Office hours as an editable part (key "hours", same on every page; the Spanish page has its own value)."""
    return f'<span{ed("hours", "Office hours")}>{HOURS_ES if lang == "es" else HOURS}</span>'


def faq_key(q):
    return "faq-" + re.sub(r"[^a-z0-9]+", "-", q.lower()).strip("-")[:48]


def tel(n):
    return "tel:+1" + n.replace("-", "")


# ---------------------------------------------------------------- looks
LOOKS = {
    1: {
        "name": "Schoolhouse",
        "blurb": "Sister site to the ESE Mental Health mockup: soft ice blue, sunny yellow highlights, rounded cards and chunky buttons. Feels friendly for parents and students.",
        "fonts": "family=Outfit:wght@500;600;700;800&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700",
        "logo": "logo.png",
        "hero": "illustration",
        # ESE blue palette (Dec 20): the illustration's yellow, green and peach become blues from the logo.
        "svg": {"#dfecf8": "#dce8f6", "#fdf1d8": "#dce8f6", "#f5b942": "#8db3e0", "#1f4f8f": "#173a63", "#3a6fb5": "#24579a",
                "#eef5fb": "#f3f7fc", "#f6dccd": "#bcd5f2", "#152238": "#1b2635", "#4f9d7e": "#4478bb", "#e2f2ea": "#dce8f6",
                "#e58a6a": "#4478bb", "#9a6a0a": "#173a63", "#4b5b72": "#525e6e"},
    },
    2: {
        "name": "Clinic Clean",
        "blurb": "Crisp white and navy with a teal accent, a real photo up front and tidy, thin-lined cards. Reads like a modern medical practice.",
        "fonts": "family=Plus+Jakarta+Sans:wght@400;500;600;700;800",
        "logo": "logo.png",
        "hero": "photo",
    },
    3: {
        "name": "Georgia Bold",
        "blurb": "Deep navy and warm cream with a serif headline and big numbers. Confident and editorial, stands out from other telehealth sites.",
        "fonts": "family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&family=Inter:wght@400;500;600;700",
        "logo": "logo-white.png",
        "hero": "bold",
    },
    # Round 2 (Dec 11): John asked for three more, closer to Look 1.
    4: {
        "label": "1A",
        "name": "Schoolhouse Sunny",
        "blurb": "Look 1 warmed up: cream background, sunny yellow buttons and peach accents. The most cheerful of the set.",
        "fonts": "family=Outfit:wght@500;600;700;800&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700",
        "logo": "logo.png",
        "hero": "illustration",
        "family": 1,
        "svg": {"#dfecf8": "#fdecc8", "#eef5fb": "#fff8ec", "#c9def3": "#f3d9a4", "#3a6fb5": "#e58a6a", "#e58a6a": "#3a6fb5"},
    },
    5: {
        "label": "1B",
        "name": "Schoolhouse Fresh",
        "blurb": "Look 1 in a fresh wellness green with blue and yellow touches. Calm and healthy, still friendly for families.",
        "fonts": "family=Outfit:wght@500;600;700;800&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700",
        "logo": "logo.png",
        "hero": "illustration",
        "family": 1,
        "svg": {"#3a6fb5": "#3f8f70", "#1f4f8f": "#2c6b52", "#dfecf8": "#dcefe5", "#eef5fb": "#eef7f2", "#c9def3": "#bfe0cf", "#4f9d7e": "#3a6fb5", "#e2f2ea": "#dfecf8"},
    },
    6: {
        "label": "1C",
        "name": "Schoolhouse Photo",
        "blurb": "Look 1's colors and rounded cards, with a real photo in the hero and floating info cards. Friendly, but more grown-up.",
        "fonts": "family=Outfit:wght@500;600;700;800&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,700",
        "logo": "logo.png",
        "hero": "photo-round",
        "family": 1,
    },
    # Blend 2 (Dec 23 2026): the same look as the new ESE Mental Health and Ambassadors sites. Its whole
    # stylesheet is BLEND2_CSS (it doesn't build on Look 1). Buttons and links carry no arrow.
    7: {
        "label": "Blend 2",
        "name": "Blend 2",
        "blurb": "ESE blue with a big photo, white space, full-width bands and simple rounded cards.",
        "fonts": "family=DM+Sans:opsz,wght@9..40,400;9..40,600;9..40,700&family=Outfit:wght@600;700;800",
        "logo": "logo.png",
        "hero": "blend",
        "arrows": False,
    },
}

for _n, _lk in LOOKS.items():
    _lk.setdefault("label", str(_n))
    _lk.setdefault("family", _n)


def fam(look):
    return LOOKS[look]["family"]

BASE_CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth;overflow-x:clip}body{margin:0;-webkit-font-smoothing:antialiased;line-height:1.6}
img{max-width:100%;display:block}a{color:inherit}
.wrap{width:min(1180px,100% - 40px);margin-inline:auto}
.skip{position:absolute;left:-999px;top:8px;padding:8px 14px;z-index:100;background:#000;color:#fff}.skip:focus{left:12px}
.ic{width:1.15em;height:1.15em;flex:0 0 auto}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:.5em;font-weight:700;text-decoration:none;min-height:46px;padding:0 1.25em;transition:.15s;cursor:pointer;border:0;font-size:1rem;white-space:nowrap}
.btn .ic{width:18px;height:18px}
.preview-flag{position:fixed;right:12px;bottom:12px;z-index:200;background:#111;color:#fff;font:600 12px/1 system-ui,sans-serif;padding:9px 12px;border-radius:999px;text-decoration:none;opacity:.85}
.preview-flag:hover{opacity:1}
nav.main ul{list-style:none;margin:0;padding:0;display:flex;gap:2px}
nav.main a{display:block;text-decoration:none;padding:.55em .85em;font-weight:600;font-size:.96rem}
.menu-btn{display:none;width:46px;height:46px;border:0;align-items:center;justify-content:center;cursor:pointer;background:transparent;color:inherit}
.menu-btn .ic{width:24px;height:24px}
@media (max-width:1020px){.menu-btn{display:inline-flex}nav.main{position:absolute;left:16px;right:16px;top:calc(100% + 6px);display:none;z-index:60}nav.main.open{display:block}nav.main ul{flex-direction:column;padding:10px}nav.main a{padding:.85em 1em;font-size:1.05rem}.hdr-actions .btn-ghost{display:none}}
.grid{display:grid;gap:22px}.g2{grid-template-columns:repeat(2,1fr)}.g3{grid-template-columns:repeat(3,1fr)}.g4{grid-template-columns:repeat(4,1fr)}
@media (max-width:900px){.g3,.g4{grid-template-columns:1fr 1fr}}@media (max-width:640px){.g2,.g3,.g4{grid-template-columns:1fr}}
details summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:16px;align-items:center}
details summary::-webkit-details-marker{display:none}
details summary::after{content:"+";font-size:1.5em;line-height:1;font-weight:400;transition:.2s}
details[open] summary::after{transform:rotate(45deg)}
.split{display:grid;grid-template-columns:1fr 1fr;gap:56px;align-items:center}
@media (max-width:900px){.split{grid-template-columns:1fr;gap:32px}}
.ticks{list-style:none;padding:0;margin:0;display:grid;gap:10px}
.ticks li{display:flex;gap:10px;align-items:flex-start}
.ticks li::before{content:"";flex:0 0 20px;height:20px;margin-top:3px;border-radius:50%;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Ccircle cx='12' cy='12' r='12'/%3E%3C/svg%3E");mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 0a12 12 0 1 0 0 24 12 12 0 0 0 0-24Zm-1.6 17.2-5-5 1.8-1.8 3.2 3.2 6.8-6.8 1.8 1.8Z'/%3E%3C/svg%3E") center/contain no-repeat}
.cols2{columns:2;column-gap:40px}@media (max-width:640px){.cols2{columns:1}}
.cols2 li{break-inside:avoid;margin-bottom:10px}
.faq-top{padding-top:8px;padding-bottom:0}section.faq-sec{padding-top:44px;padding-bottom:44px}
@media (min-width:901px){.faq-sec .split>div:first-child{position:sticky;top:120px}}.crisis-box{background:#fff;border:2px solid #b42318;border-left-width:8px;color:#1b2635;border-radius:14px;padding:14px 18px;font-size:1.02rem}
.site-notice{background:#fff3cd;color:#4a3606;border-bottom:1px solid #e0b64a;text-align:center;padding:10px 16px;font-weight:700}.site-notice[hidden]{display:none}
.crisis-box a{color:#b42318;font-weight:800}.staff-note{background:#fff7d6;border:1px dashed #a16207;color:#4a3606;border-radius:12px;padding:12px 16px;font-size:.92rem;margin:14px 0 0}
.faq-tools{margin:26px 0 0}.faq-tools label{display:block;font-weight:700;margin-bottom:6px}
.faq-tools input{width:100%;max-width:520px;font:inherit;padding:12px 14px;border:2px solid #8aa0b8;border-radius:12px;background:#fff;color:inherit}
.faq-count{min-height:1.4em;margin:6px 0 0;font-size:.92rem}.faq-topics ul{list-style:none;padding:0;margin:14px 0 0;display:flex;flex-wrap:wrap;gap:8px}
.faq-topics a{display:inline-block;padding:8px 14px;border-radius:999px;background:#fff;border:1px solid #c7d3e0;color:inherit;text-decoration:none;font-weight:600;font-size:.93rem}
.faq-topics a:hover{text-decoration:underline}.faq-h{font-size:clamp(1.5rem,2.6vw,2rem)}.faq-intro{margin:12px 0 0}
.faq-back{display:inline-block;margin-top:14px;font-size:.92rem;font-weight:600}.faq-sec{scroll-margin-top:90px}.faq-none{padding:20px 0;font-weight:600}
.faq details p a{font-weight:700}
"""

CSS = {
1: """
:root{--ice:#eef5fb;--ice2:#dfecf8;--sky:#c9def3;--blue:#3a6fb5;--blued:#1f4f8f;--ink:#152238;--ink2:#4b5b72;--sun:#f5b942;--sunsoft:#fdf1d8;--leaf:#4f9d7e;--leafsoft:#e2f2ea;--peach:#f6dccd;--d:"Outfit",system-ui,sans-serif;--b:"DM Sans",system-ui,sans-serif}
body{font-family:var(--b);color:var(--ink);background:var(--ice)}
h1,h2,h3,h4{font-family:var(--d);margin:0;line-height:1.1;letter-spacing:-.015em}
h2{font-size:clamp(1.9rem,3.6vw,2.8rem);font-weight:700}h3{font-size:1.25rem;font-weight:700}
:focus-visible{outline:3px solid var(--sun);outline-offset:3px;border-radius:8px}
.btn{font-family:var(--d);border-radius:14px}
.btn-primary{background:var(--blue);color:#fff;box-shadow:0 6px 0 var(--blued)}.btn-primary:hover{transform:translateY(2px);box-shadow:0 4px 0 var(--blued)}
.btn-ghost{background:#fff;color:var(--ink);box-shadow:0 6px 0 var(--sky)}.btn-ghost:hover{transform:translateY(2px);box-shadow:0 4px 0 var(--sky)}
.hdr-actions .btn{box-shadow:none;min-height:42px}.hdr-actions .btn-ghost{background:var(--ice)}.hdr-actions .btn-primary:hover{transform:none;background:var(--blued)}
.chip{display:inline-flex;align-items:center;gap:.5em;font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--blued);background:#fff;padding:.45em .9em;border-radius:999px}
.chip::before{content:"";width:8px;height:8px;border-radius:3px;background:var(--sun);transform:rotate(45deg)}
.topline{background:var(--blued);color:#dbe8f7;font-size:.9rem}.topline .wrap{display:flex;justify-content:space-between;align-items:center;gap:14px;min-height:40px;flex-wrap:wrap}
.topline a{color:#fff;font-weight:700;text-decoration:none}
header.site{position:sticky;top:0;z-index:50;padding:12px 0}
.bar{position:relative;background:rgba(255,255,255,.95);backdrop-filter:blur(10px);border-radius:20px;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px 12px 10px 20px;box-shadow:0 10px 30px -18px rgba(21,34,56,.35)}
.brand img{height:46px;width:auto}
nav.main a{color:var(--ink2);border-radius:12px}nav.main a:hover,nav.main a[aria-current]{background:var(--ice);color:var(--blued)}
nav.main{background:#fff;border-radius:20px}@media (min-width:1021px){nav.main{background:none}}
.hdr-actions{display:flex;gap:8px;align-items:center}
.menu-btn{background:var(--ice);border-radius:12px}
section{padding:80px 0}
.hero{padding:30px 0 70px}
.hero .split{grid-template-columns:1.05fr 1fr}
.hero h1{font-size:clamp(2.5rem,5.4vw,4.3rem);font-weight:800;margin:18px 0 18px}
.hero h1 .u{background:linear-gradient(transparent 62%,var(--sunsoft) 62%,var(--sunsoft) 92%,transparent 92%)}
.hero p.lead{font-size:1.15rem;color:var(--ink2);max-width:46ch;margin:0}
.ctas{display:flex;gap:16px;flex-wrap:wrap;margin-top:30px}
.badges{display:flex;gap:10px;flex-wrap:wrap;margin-top:28px}.badges span{display:inline-flex;gap:8px;align-items:center;background:#fff;border-radius:12px;padding:8px 12px;font-weight:600;font-size:.92rem;color:var(--blued)}
.badges .ic{color:var(--leaf)}
.hero-art svg{width:100%;height:auto}
.sec-head{max-width:640px;margin-bottom:40px}.sec-head p{color:var(--ink2);font-size:1.08rem;margin:.7em 0 0}.sec-head h2{margin-top:14px}
.center{text-align:center;margin-inline:auto}
.panel{background:#fff;border-radius:32px;padding:48px;box-shadow:0 30px 60px -40px rgba(21,34,56,.35)}
@media (max-width:640px){.panel{padding:26px;border-radius:24px}}
.steps{counter-reset:s}.step{background:var(--ice);border-radius:22px;padding:26px;position:relative}
.step .n{font-family:var(--d);font-weight:800;font-size:1.1rem;width:44px;height:44px;border-radius:14px;display:grid;place-items:center;background:var(--blue);color:#fff;margin-bottom:16px;box-shadow:0 4px 0 var(--blued)}
.step:nth-child(2) .n{background:var(--sun);color:var(--ink);box-shadow:0 4px 0 #c98f1f}.step:nth-child(3) .n{background:var(--leaf);box-shadow:0 4px 0 #357a5f}.step:nth-child(4) .n{background:#e58a6a;box-shadow:0 4px 0 #b9603f}
.step p{color:var(--ink2);margin:.5em 0 0}
.card{background:#fff;border-radius:24px;padding:30px;display:flex;flex-direction:column;gap:12px;box-shadow:0 20px 40px -32px rgba(21,34,56,.4)}
.card p{color:var(--ink2);margin:0;flex:1}
.card .tile{width:54px;height:54px;border-radius:16px;display:grid;place-items:center;background:var(--ice2);color:var(--blued)}
.card .tile .ic{width:28px;height:28px}
.card:nth-child(3n+2) .tile{background:var(--sunsoft);color:#9a6a0a}.card:nth-child(3n) .tile{background:var(--leafsoft);color:#2f6e55}
.more{font-weight:700;color:var(--blued);text-decoration:none;display:inline-flex;gap:6px;align-items:center}.more:hover{text-decoration:underline}
.prices .price{background:#fff;border-radius:24px;padding:30px;text-align:center}
.price b{display:block;font-family:var(--d);font-size:3rem;line-height:1;color:var(--blued)}
.price h3{margin:12px 0 6px}.price p{margin:0;color:var(--ink2)}
.price.hl{background:var(--blue);color:#fff}.price.hl b,.price.hl p{color:#fff}
.band{background:var(--blued);color:#fff;border-radius:32px;padding:56px;position:relative;overflow:hidden}
.band::after{content:"";position:absolute;right:-60px;top:-60px;width:240px;height:240px;border-radius:50%;background:rgba(255,255,255,.07)}
.band p{color:#dbe8f7}.band .btn-ghost{box-shadow:0 6px 0 #0f3566}
@media (max-width:640px){.band{padding:30px;border-radius:24px}}
.quote{background:#fff;border-radius:24px;padding:30px;margin:0;display:flex;flex-direction:column;gap:18px}
.quote blockquote{margin:0;font-size:1.05rem}.quote figcaption{font-size:.92rem;color:var(--ink2)}.quote figcaption b{display:block;color:var(--ink);font-family:var(--d)}
.quote:nth-child(2){background:var(--blue);color:#fff}.quote:nth-child(2) figcaption,.quote:nth-child(2) figcaption b{color:#fff}
.quote::before{content:"\\201C";font-family:var(--d);font-size:3.5rem;line-height:.6;color:var(--sun)}
.faq details{background:#fff;border-radius:16px;padding:18px 22px;margin-bottom:10px}.faq summary{font-weight:700;font-family:var(--d);font-size:1.05rem}
.faq details p{margin:.8em 0 0;color:var(--ink2)}
.news{background:#fff;border-radius:22px;padding:24px;text-decoration:none;display:flex;flex-direction:column;gap:10px}.news:hover{box-shadow:0 0 0 2px var(--sky)}
.news small{font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:#2e7558;font-size:.72rem}.news h3{font-size:1.08rem}.news span{color:var(--ink2);font-size:.9rem;margin-top:auto}
.es{background:var(--sunsoft);border-radius:28px;padding:34px 40px;display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap}
.es h2{font-size:1.7rem}.es p{margin:.3em 0 0;color:var(--ink2)}
.page-hero{padding:40px 0 30px}.page-hero h1{font-size:clamp(2.2rem,4.6vw,3.6rem);margin:16px 0 14px}.page-hero p{font-size:1.15rem;color:var(--ink2);max-width:60ch;margin:0}
.choice{background:#fff;border-radius:24px;padding:30px;display:flex;flex-direction:column;gap:12px;border:2px solid transparent;text-decoration:none}.choice:hover{border-color:var(--blue)}
.choice .tile{width:58px;height:58px;border-radius:18px;display:grid;place-items:center;background:var(--ice2);color:var(--blued)}.choice .tile .ic{width:30px;height:30px}
.choice p{margin:0;color:var(--ink2);flex:1}
.contact-card{background:#fff;border-radius:22px;padding:24px;display:flex;gap:16px;align-items:center;text-decoration:none}.contact-card .tile{width:50px;height:50px;border-radius:14px;background:var(--ice2);color:var(--blued);display:grid;place-items:center}
.contact-card small{display:block;color:var(--ink2)}.contact-card b{font-family:var(--d);font-size:1.15rem}
.pill-list{display:flex;flex-wrap:wrap;gap:10px;list-style:none;padding:0;margin:0}.pill-list li{background:#fff;border-radius:999px;padding:8px 16px;font-weight:600}
.ticks li::before{background:var(--leaf)}
footer.site{background:var(--ink);color:#c7d3e3;padding:64px 0 28px;margin-top:40px}
footer.site h2{color:#fff;font-size:1rem;margin-bottom:12px}footer.site a{color:#c7d3e3;text-decoration:none}footer.site a:hover{color:#fff}
.foot-grid{display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;gap:32px}@media (max-width:800px){.foot-grid{grid-template-columns:1fr 1fr}}
.foot-grid ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.foot-logo{background:#fff;border-radius:14px;padding:10px 14px;display:inline-block}.foot-logo img{height:40px}
.legal{border-top:1px solid #2a3a55;margin-top:40px;padding-top:20px;font-size:.88rem}
.video-tile{display:flex;align-items:center;gap:14px;background:#fff;border-radius:18px;padding:12px 18px 12px 12px;text-decoration:none;font-weight:700;color:var(--blued);width:max-content;max-width:100%}
.video-tile i{width:44px;height:44px;border-radius:12px;background:var(--sun);display:grid;place-items:center;color:var(--ink)}
""",
2: """
:root{--navy:#0b2545;--ink:#13243b;--ink2:#51627a;--line:#dfe6ef;--soft:#f4f7fb;--blue:#1d5fbf;--teal:#0e8a7e;--tealsoft:#e3f4f1;--d:"Plus Jakarta Sans",system-ui,sans-serif}
body{font-family:var(--d);color:var(--ink);background:#fff}
h1,h2,h3,h4{margin:0;line-height:1.15;letter-spacing:-.02em;color:var(--navy)}
h2{font-size:clamp(1.8rem,3.2vw,2.5rem);font-weight:800}h3{font-size:1.15rem;font-weight:700}
:focus-visible{outline:3px solid var(--teal);outline-offset:2px}
.btn{border-radius:10px}
.btn-primary{background:var(--teal);color:#fff}.btn-primary:hover{background:#0a6f65}
.btn-ghost{background:#fff;color:var(--navy);box-shadow:inset 0 0 0 1.5px var(--line)}.btn-ghost:hover{box-shadow:inset 0 0 0 1.5px var(--navy)}
.chip{display:inline-block;font-size:.8rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--teal)}
.topline{background:var(--soft);color:var(--ink2);font-size:.88rem;border-bottom:1px solid var(--line)}.topline .wrap{display:flex;justify-content:space-between;align-items:center;gap:14px;min-height:38px;flex-wrap:wrap}
.topline a{color:var(--navy);font-weight:700;text-decoration:none}
header.site{position:sticky;top:0;z-index:50;background:#fff;border-bottom:1px solid var(--line)}
.bar{position:relative;display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:76px}
.brand img{height:50px;width:auto}
nav.main a{color:var(--ink);border-radius:8px}nav.main a:hover{color:var(--teal)}nav.main a[aria-current]{color:var(--teal);box-shadow:inset 0 -2px 0 var(--teal);border-radius:0}
@media (max-width:1020px){nav.main{background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 20px 40px -20px rgba(11,37,69,.3)}nav.main a[aria-current]{box-shadow:none}}
.hdr-actions{display:flex;gap:10px;align-items:center}
section{padding:84px 0}
.hero{padding:0;background:linear-gradient(180deg,var(--soft),#fff)}
.hero .split{grid-template-columns:1fr 1.05fr;gap:48px;min-height:560px}
.hero-copy{padding:56px 0}
.hero h1{font-size:clamp(2.4rem,4.8vw,3.9rem);font-weight:800;margin:14px 0 18px}
.hero h1 em{font-style:normal;color:var(--teal)}
.hero p.lead{font-size:1.15rem;color:var(--ink2);max-width:48ch;margin:0}
.ctas{display:flex;gap:12px;flex-wrap:wrap;margin-top:28px}
.badges{display:flex;gap:22px;flex-wrap:wrap;margin-top:30px;padding-top:24px;border-top:1px solid var(--line)}
.badges span{display:inline-flex;gap:8px;align-items:center;font-weight:600;font-size:.93rem;color:var(--ink)}.badges .ic{color:var(--teal)}
.hero-photo{position:relative;align-self:stretch;margin-right:calc((100vw - min(1180px,100vw - 40px)) / -2)}
.hero-photo img{width:100%;height:100%;object-fit:cover;border-radius:28px 0 0 28px;min-height:420px}
.float-card{position:absolute;left:-28px;bottom:40px;background:#fff;border-radius:16px;padding:16px 20px;box-shadow:0 24px 48px -20px rgba(11,37,69,.45);display:flex;gap:14px;align-items:center;max-width:300px}
.float-card i{width:44px;height:44px;border-radius:12px;background:var(--tealsoft);color:var(--teal);display:grid;place-items:center}.float-card b{display:block;color:var(--navy)}.float-card small{color:var(--ink2)}
@media (max-width:900px){.hero-photo{margin-right:0}.hero-photo img{border-radius:20px;min-height:300px}.float-card{left:16px;bottom:16px}.hero-copy{padding:40px 0 0}}
.stats{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:0}
.stats .grid{gap:0}.stat{padding:30px 24px;border-left:1px solid var(--line)}.stat:first-child{border-left:0}
.stat b{display:block;font-size:2rem;font-weight:800;color:var(--navy);line-height:1.1}.stat span{color:var(--ink2);font-size:.95rem}
@media (max-width:900px){.stat:nth-child(3){border-left:0}.stat{border-top:1px solid var(--line)}}
.sec-head{max-width:640px;margin-bottom:44px}.sec-head p{color:var(--ink2);font-size:1.06rem;margin:.6em 0 0}.sec-head h2{margin-top:8px}
.center{text-align:center;margin-inline:auto}
.panel{background:var(--soft);border-radius:20px;padding:48px}@media (max-width:640px){.panel{padding:24px}}
.steps{position:relative}.step{padding:26px 22px;border:1px solid var(--line);border-radius:14px;background:#fff}
.step .n{font-weight:800;font-size:.85rem;color:var(--teal);letter-spacing:.08em;margin-bottom:22px;display:flex;align-items:center;gap:10px}
.step .n::after{content:"";flex:1;height:1px;background:var(--line)}
.step p{color:var(--ink2);margin:.5em 0 0;font-size:.97rem}
.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:28px;display:flex;flex-direction:column;gap:12px;transition:.15s}
.card:hover{border-color:var(--teal);box-shadow:0 18px 40px -28px rgba(11,37,69,.35)}
.card p{color:var(--ink2);margin:0;flex:1}
.card .tile{width:48px;height:48px;border-radius:12px;display:grid;place-items:center;background:var(--tealsoft);color:var(--teal)}.card .tile .ic{width:24px;height:24px}
.more{font-weight:700;color:var(--teal);text-decoration:none;display:inline-flex;gap:6px;align-items:center}.more:hover{text-decoration:underline}
.prices .price{border:1px solid var(--line);border-radius:14px;padding:28px;background:#fff}
.price b{display:block;font-size:2.6rem;font-weight:800;color:var(--navy);line-height:1}
.price h3{margin:12px 0 6px;font-size:1rem;color:var(--teal);text-transform:uppercase;letter-spacing:.05em}.price p{margin:0;color:var(--ink2)}
.price.hl{border:2px solid var(--teal)}
.band{background:var(--navy);color:#fff;border-radius:20px;padding:56px;display:grid;grid-template-columns:1.3fr 1fr;gap:32px;align-items:center}
.band h2{color:#fff}.band p{color:#c4d2e6}.band .btn-ghost{box-shadow:none}
@media (max-width:800px){.band{grid-template-columns:1fr;padding:30px}}
.quote{border:1px solid var(--line);border-radius:14px;padding:28px;margin:0;display:flex;flex-direction:column;gap:18px;background:#fff}
.quote blockquote{margin:0;font-size:1.02rem;color:var(--ink)}.quote figcaption{font-size:.9rem;color:var(--ink2);border-top:1px solid var(--line);padding-top:14px}.quote figcaption b{display:block;color:var(--navy)}
.quote::before{content:"";display:block;width:40px;height:4px;border-radius:2px;background:var(--teal)}
.faq details{border-bottom:1px solid var(--line);padding:20px 4px}.faq summary{font-weight:700;color:var(--navy);font-size:1.04rem}.faq summary::after{color:var(--teal)}
.faq details p{margin:.7em 0 0;color:var(--ink2)}
.news{border:1px solid var(--line);border-radius:14px;padding:22px;text-decoration:none;display:flex;flex-direction:column;gap:10px}.news:hover{border-color:var(--teal)}
.news small{font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:var(--teal);font-size:.72rem}.news h3{font-size:1.02rem}.news span{color:var(--ink2);font-size:.88rem;margin-top:auto}
.es{border:1px solid var(--line);border-left:5px solid var(--teal);border-radius:12px;padding:28px 34px;display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap}
.es h2{font-size:1.5rem}.es p{margin:.3em 0 0;color:var(--ink2)}
.page-hero{padding:56px 0 46px;background:var(--soft);border-bottom:1px solid var(--line)}.page-hero h1{font-size:clamp(2.1rem,4.2vw,3.2rem);margin:10px 0 12px}.page-hero p{font-size:1.12rem;color:var(--ink2);max-width:62ch;margin:0}
.choice{border:1px solid var(--line);border-radius:14px;padding:28px;display:flex;flex-direction:column;gap:12px;text-decoration:none;background:#fff}.choice:hover{border-color:var(--teal);box-shadow:0 18px 40px -28px rgba(11,37,69,.35)}
.choice .tile{width:52px;height:52px;border-radius:12px;display:grid;place-items:center;background:var(--tealsoft);color:var(--teal)}.choice .tile .ic{width:26px;height:26px}
.choice p{margin:0;color:var(--ink2);flex:1}
.contact-card{border:1px solid var(--line);border-radius:14px;padding:22px;display:flex;gap:16px;align-items:center;text-decoration:none}.contact-card .tile{width:46px;height:46px;border-radius:12px;background:var(--tealsoft);color:var(--teal);display:grid;place-items:center}
.contact-card small{display:block;color:var(--ink2)}.contact-card b{font-size:1.1rem;color:var(--navy)}
.pill-list{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:0}.pill-list li{border:1px solid var(--line);border-radius:8px;padding:7px 14px;font-weight:600;background:#fff}
.ticks li::before{background:var(--teal)}
footer.site{background:var(--navy);color:#b8c7dc;padding:64px 0 28px;margin-top:40px}
footer.site h2{color:#fff;font-size:.95rem;margin-bottom:12px}footer.site a{color:#b8c7dc;text-decoration:none}footer.site a:hover{color:#fff}
.foot-grid{display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;gap:32px}@media (max-width:800px){.foot-grid{grid-template-columns:1fr 1fr}}
.foot-grid ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.foot-logo{background:#fff;border-radius:10px;padding:8px 12px;display:inline-block}.foot-logo img{height:40px}
.legal{border-top:1px solid #23406a;margin-top:40px;padding-top:20px;font-size:.86rem}
.video-tile{display:inline-flex;align-items:center;gap:12px;text-decoration:none;font-weight:700;color:var(--navy)}
.video-tile i{width:42px;height:42px;border-radius:50%;border:1.5px solid var(--line);display:grid;place-items:center;color:var(--teal)}
.alt{background:var(--soft)}
""",
3: """
:root{--navy:#0b1f3a;--navy2:#132d52;--cream:#fbf6ec;--cream2:#f3ead8;--ink:#1a2233;--ink2:#56607a;--sun:#f5b942;--sund:#d69a1f;--coral:#e8775a;--sky:#9ec5ff;--d:"Fraunces",Georgia,serif;--b:"Inter",system-ui,sans-serif}
body{font-family:var(--b);color:var(--ink);background:var(--cream)}
h1,h2,h3,h4{font-family:var(--d);margin:0;line-height:1.05;letter-spacing:-.01em;font-weight:600}
h2{font-size:clamp(2rem,4vw,3.2rem)}h3{font-size:1.35rem}
h2 em,h1 em{font-style:italic;color:var(--sund)}
:focus-visible{outline:3px solid var(--sun);outline-offset:3px}
.btn{border-radius:999px;font-family:var(--b)}
.btn-primary{background:var(--sun);color:var(--navy)}.btn-primary:hover{background:#ffc95c}
.btn-ghost{background:transparent;color:inherit;box-shadow:inset 0 0 0 1.5px currentColor}.btn-ghost:hover{background:rgba(255,255,255,.08)}
.chip{display:inline-flex;gap:10px;align-items:center;font-size:.8rem;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--sund)}
.chip::before{content:"";width:28px;height:2px;background:currentColor}
.topline{background:#07162b;color:#9fb2cf;font-size:.86rem}.topline .wrap{display:flex;justify-content:space-between;align-items:center;gap:14px;min-height:38px;flex-wrap:wrap}
.topline a{color:var(--sun);font-weight:600;text-decoration:none}
header.site{position:sticky;top:0;z-index:50;background:var(--navy);color:#fff}
.bar{position:relative;display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:78px}
.brand img{height:48px;width:auto}
nav.main a{color:#d5e0f0}nav.main a:hover{color:#fff}nav.main a[aria-current]{color:var(--sun)}
@media (max-width:1020px){nav.main{background:var(--navy2);border-radius:16px;box-shadow:0 20px 40px -10px rgba(0,0,0,.5)}}
.hdr-actions{display:flex;gap:10px;align-items:center}.hdr-actions .btn{min-height:42px}
section{padding:96px 0}
.hero{background:var(--navy);color:#fff;padding:56px 0 0;position:relative;overflow:hidden}
.hero .split{grid-template-columns:1.15fr .85fr;align-items:end}
.hero h1{font-size:clamp(2.8rem,6.4vw,5.6rem);margin:20px 0 22px}
.hero p.lead{font-size:1.18rem;color:#c3d1e6;max-width:48ch;margin:0}
.hero .chip{color:var(--sun)}
.ctas{display:flex;gap:14px;flex-wrap:wrap;margin-top:34px}
.badges{display:flex;gap:26px;flex-wrap:wrap;margin:44px 0 0;padding:22px 0 56px;border-top:1px solid #23406a}
.badges span{display:inline-flex;gap:8px;align-items:center;font-size:.92rem;color:#c3d1e6}.badges .ic{color:var(--sun)}
.hero-art{position:relative;align-self:end;z-index:1}
.hero-art .frame{border-radius:240px 240px 0 0;overflow:hidden;aspect-ratio:4/5;background:var(--navy2);border:10px solid var(--navy2);border-bottom:0}
.hero-art .frame img{width:100%;height:100%;object-fit:cover;object-position:58% center;filter:saturate(.9)}
.hero-art .sticker{position:absolute;left:-36px;top:60px;width:132px;height:132px;border-radius:50%;background:var(--sun);color:var(--navy);display:grid;place-items:center;text-align:center;font-family:var(--d);font-weight:700;line-height:1.05;font-size:1.05rem;transform:rotate(-10deg);padding:14px}
.hero-art .sticker b{display:block;font-size:2.1rem}
.pulse{position:absolute;left:0;right:0;bottom:-2px;height:56px;z-index:0;color:var(--sun);opacity:.9;pointer-events:none}
@media (max-width:900px){.hero-art{max-width:380px;margin:0 auto}.hero-art .sticker{left:-10px}}
.sec-head{max-width:700px;margin-bottom:48px}.sec-head p{color:var(--ink2);font-size:1.1rem;margin:.8em 0 0}.sec-head h2{margin-top:16px}
.center{text-align:center;margin-inline:auto}.center .chip{justify-content:center}
.panel{background:#fff;border-radius:6px;padding:52px;box-shadow:0 1px 0 var(--cream2)}@media (max-width:640px){.panel{padding:26px}}
.steps{gap:0}.step{padding:8px 28px 8px 0;border-right:1px solid var(--cream2);margin-right:28px}.step:last-child{border-right:0;margin-right:0}
@media (max-width:900px){.step{border-right:0;margin-right:0;border-top:1px solid var(--cream2);padding:24px 0}}
.step .n{font-family:var(--d);font-size:4.2rem;font-weight:700;line-height:1;color:var(--sun);margin-bottom:12px}
.step p{color:var(--ink2);margin:.5em 0 0}
.card{background:#fff;padding:34px;display:flex;flex-direction:column;gap:14px;border-top:4px solid var(--navy);border-radius:2px}
.card:nth-child(3n+2){border-top-color:var(--sun)}.card:nth-child(3n){border-top-color:var(--coral)}
.card p{color:var(--ink2);margin:0;flex:1}
.card .tile{color:var(--navy)}.card .tile .ic{width:34px;height:34px}
.more{font-weight:600;color:var(--navy);text-decoration:none;display:inline-flex;gap:8px;align-items:center;border-bottom:2px solid var(--sun);padding-bottom:2px;width:max-content}
.dark{background:var(--navy);color:#fff}.dark .more{color:#fff}.dark .card h3{color:var(--navy)}.dark h2,.dark h3{color:#fff}.dark .sec-head p{color:#c3d1e6}
.prices .price{border:1px solid #23406a;padding:34px;border-radius:4px}
.price b{display:block;font-family:var(--d);font-size:4rem;line-height:1;color:var(--sun)}
.price h3{margin:14px 0 6px}.price p{margin:0;color:#c3d1e6}
.price.hl{background:var(--navy2)}
.band{background:var(--sun);color:var(--navy);padding:64px;display:grid;grid-template-columns:1.4fr 1fr;gap:32px;align-items:center;border-radius:4px}
.band p{color:#3d3420}.band .btn-primary{background:var(--navy);color:#fff}.band .btn-primary:hover{background:var(--navy2)}
@media (max-width:800px){.band{grid-template-columns:1fr;padding:32px}}
.quote{margin:0;display:flex;flex-direction:column;gap:22px;padding:8px 0}
.quote blockquote{margin:0;font-family:var(--d);font-size:1.4rem;line-height:1.35;font-weight:500}
.quote figcaption{font-size:.92rem;color:var(--ink2)}.quote figcaption b{display:block;color:var(--ink)}
.quote::before{content:"\\201C";font-family:var(--d);font-size:5rem;line-height:.5;color:var(--sun);height:30px}
.faq details{border-top:1px solid var(--cream2);padding:22px 0}.faq details:last-child{border-bottom:1px solid var(--cream2)}
.faq summary{font-family:var(--d);font-size:1.25rem;font-weight:600}.faq summary::after{color:var(--sund)}
.faq details p{margin:.8em 0 0;color:var(--ink2);max-width:70ch}
.news{text-decoration:none;display:flex;flex-direction:column;gap:10px;border-top:2px solid var(--navy);padding-top:18px}.news:hover h3{text-decoration:underline;text-decoration-color:var(--sun)}
.news small{font-weight:600;text-transform:uppercase;letter-spacing:.1em;color:var(--sund);font-size:.72rem}.news h3{font-size:1.25rem}.news span{color:var(--ink2);font-size:.88rem;margin-top:auto}
.es{background:var(--navy2);color:#fff;padding:40px 44px;display:flex;justify-content:space-between;align-items:center;gap:20px;flex-wrap:wrap;border-radius:4px}
.es h2{font-size:2rem;color:#fff}.es p{margin:.3em 0 0;color:#c3d1e6}
.page-hero{background:var(--navy);color:#fff;padding:70px 0 64px}.page-hero .chip{color:var(--sun)}.page-hero h1{font-size:clamp(2.4rem,5vw,4.2rem);margin:16px 0 16px}.page-hero p{font-size:1.15rem;color:#c3d1e6;max-width:60ch;margin:0}
.choice{background:#fff;padding:32px;display:flex;flex-direction:column;gap:12px;text-decoration:none;border-top:4px solid var(--navy);border-radius:2px;transition:.15s}.choice:hover{transform:translateY(-3px);box-shadow:0 20px 40px -26px rgba(11,31,58,.5)}
.choice:nth-child(2){border-top-color:var(--sun)}.choice:nth-child(3){border-top-color:var(--coral)}
.choice .tile{color:var(--navy)}.choice .tile .ic{width:36px;height:36px}
.choice p{margin:0;color:var(--ink2);flex:1}
.contact-card{background:#fff;padding:24px;display:flex;gap:16px;align-items:center;text-decoration:none;border-radius:2px;border-left:4px solid var(--sun)}.contact-card .tile{color:var(--navy)}.contact-card .tile .ic{width:30px;height:30px}
.contact-card small{display:block;color:var(--ink2)}.contact-card b{font-family:var(--d);font-size:1.3rem}
.pill-list{display:flex;flex-wrap:wrap;gap:10px;list-style:none;padding:0;margin:0}.pill-list li{border:1.5px solid var(--navy);border-radius:999px;padding:7px 16px;font-weight:500}
.ticks li::before{background:var(--sund)}
footer.site{background:#07162b;color:#9fb2cf;padding:72px 0 28px}
footer.site h2{color:#fff;font-family:var(--b);font-size:.82rem;text-transform:uppercase;letter-spacing:.12em;margin-bottom:14px}footer.site a{color:#c3d1e6;text-decoration:none}footer.site a:hover{color:var(--sun)}
.foot-grid{display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;gap:32px}@media (max-width:800px){.foot-grid{grid-template-columns:1fr 1fr}}
.foot-grid ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.foot-logo img{height:52px}
.legal{border-top:1px solid #1d3355;margin-top:44px;padding-top:20px;font-size:.86rem}
.video-tile{display:inline-flex;align-items:center;gap:12px;text-decoration:none;font-weight:600;color:inherit}
.video-tile i{width:46px;height:46px;border-radius:50%;background:var(--sun);display:grid;place-items:center;color:var(--navy)}
.white{background:#fff}
""",
}

TAIL_CSS = """
.choice h2{font-size:1.25rem;font-weight:700}footer.site h2{line-height:1.2}
.topline .tl-r{display:flex;gap:14px;align-items:center}.topline a.lang{border:1.5px solid currentColor;border-radius:999px;padding:2px 12px;line-height:1.35}
.foot-logo img,.brand img{width:auto}
section.flush{padding-top:0}.section-text{font-size:1.08rem}
@media (max-width:900px){.hero .split{grid-template-columns:1fr;min-height:0}.hero-art{max-width:520px}}
@media (max-width:640px){.btn{white-space:normal;text-align:center;padding-block:.6em}.topline{font-size:.8rem}.topline .wrap{flex-wrap:nowrap}.hero-art .sticker{left:4px}.topline .q{display:none}.topline .wrap{justify-content:space-between}.hdr-actions .btn-primary{padding:0 1em}section{padding:56px 0}}
"""

# ESE blue palette (John, Dec 20 2026: "go with the blue"), the same values as the ESE Mental Health and Ambassadors
# sites (ese-dashboard public/tech/homepage-preview, its :root + "/* ESE blue palette */" block). Added on top of
# Look 1 for the live site only, so the archived looks keep their own colors. No gold, green or peach; crisis red
# is only for the 988 bar.
#   logo blue #4478BB · logo gray #707171 · navy #173A63 (headings, bars) · deep blue #24579A (buttons, links, focus)
#   sky #8DB3E0 (on navy only) · mist #DCE8F6 (cards) · wash #F3F7FC (alternate sections) · ink #1B2635 (text)
#   slate #525E6E (secondary text, 5.3:1 on mist) · line #D5DEE9 (borders) · crisis red #B42318 (988 bar)
BLUE_CSS = """
/* ESE blue palette (Dec 20, leadership): logo blue #4478BB + logo gray #707171 */
:root{--ice:#f3f7fc;--ice2:#dce8f6;--sky:#c9def3;--blue:#24579a;--blued:#173a63;--ink:#1b2635;--ink2:#525e6e;--sun:#8db3e0;--sunsoft:#dce8f6;--leaf:#4478bb;--leafsoft:#dce8f6;--peach:#dce8f6;--logo:#4478bb;--gray:#707171;--line:#d5dee9;--red:#b42318}
:focus-visible{outline-color:#24579a}
h1,h2{color:var(--blued)}.band h2,.price.hl h3,.quote:nth-child(2) h3,footer.site h2{color:#fff}
.chip::before{background:var(--logo)}
.hero h1 .u{background:none}
.badges .ic,.ticks li::before{color:var(--logo);background:var(--logo)}.badges .ic{background:none}
.step:nth-child(2) .n{background:var(--ice2);color:var(--blued);box-shadow:0 4px 0 #bcd5f2}
.step:nth-child(3) .n{background:var(--blued);box-shadow:0 4px 0 #0f2744}.step:nth-child(4) .n{background:var(--blue);box-shadow:0 4px 0 var(--blued)}
.card .tile,.card:nth-child(3n+2) .tile,.card:nth-child(3n) .tile{background:var(--ice2);color:var(--blued)}
.quote::before{color:var(--logo)}.quote:nth-child(2)::before{color:#fff}
.news small{color:var(--blue)}
.es{background:var(--ice2)}
.video-tile i{background:var(--ice2);color:var(--blued)}
.band .btn-ghost{box-shadow:0 6px 0 #0f2744}
.site-notice{background:var(--ice2);color:var(--blued);border-bottom:1px solid var(--line)}
.faq-topics a{border-color:var(--line)}.faq-tools input{border-color:var(--gray)}
.plans{background:#fff;border-radius:22px;padding:22px 26px;margin-top:22px;border:1px solid var(--line)}.plans h3{color:var(--blued);margin-bottom:6px}.plans p{margin:.3em 0 0;color:var(--ink2)}
/* 988 bar (every page; short version on phones) */
.crisis{background:var(--red);color:#fff;font-size:.92rem}
.crisis .wrap{display:flex;gap:6px 16px;flex-wrap:wrap;justify-content:center;align-items:center;padding:7px 0;text-align:center}
.crisis a{color:#fff;font-weight:800}
@media (max-width:560px){.crisis{font-size:.82rem}.crisis .wrap{padding:4px 0;gap:2px 10px}.crisis .cr-long{display:none}}
footer.site{background:var(--ink);color:#b8c4d6}footer.site a{color:#dbe4f0}footer.site a:hover{color:#fff}.legal{border-color:#2b3a52;color:#b8c4d6}
footer.site address{font-style:normal}
/* inner pages + JotForm placeholder slots (match the ESE Mental Health preview, PR #245) */
.split>*{min-width:0}.video-tile{white-space:normal}
section.page-body{padding-top:8px}.jotform-slot,.back-link{max-width:880px}
/* 8 menu items: one row with no wrapping above 1240px, the menu button below (English and Spanish) */
@media (min-width:1241px){nav.main a{white-space:nowrap;padding:.55em .62em}}
@media (max-width:1240px){.menu-btn{display:inline-flex}nav.main{position:absolute;left:16px;right:16px;top:calc(100% + 6px);display:none;z-index:60;background:#fff;border-radius:20px;box-shadow:0 24px 48px -24px rgba(23,58,99,.45)}nav.main.open{display:block}nav.main ul{flex-direction:column;padding:10px}nav.main a{padding:.85em 1em;font-size:1.05rem}}
.jotform-slot{background:#fff;border:2px dashed var(--sun);border-radius:24px;padding:32px;margin-top:22px}
.jotform-kicker{display:inline-block;font-size:.78rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--blued);background:var(--ice2);border-radius:999px;padding:.35em .8em;margin:0 0 12px}
.jotform-slot h2{font-size:clamp(1.4rem,2.4vw,1.9rem);margin:0 0 10px}
.jotform-slot p{color:var(--ink2);margin:0 0 10px}
.jotform-slot .jotform-fallback{font-weight:700;color:var(--ink)}.jotform-fallback a{color:var(--blue)}
@media (max-width:640px){.jotform-slot{padding:22px;border-radius:18px}}
.privacy{font-size:.93rem;color:var(--ink2);margin:14px 0 0;max-width:62ch}
.back-link{margin:0}.back-link a{font-weight:700;color:var(--blue)}
.topline .tl-r{display:flex;gap:16px;align-items:center}.topline .tl-link{font-weight:700;color:inherit}
@media (max-width:560px){.topline .tl-link{display:none}}
footer.site p a,footer.site .legal a{text-decoration:underline;text-underline-offset:2px}
.foot-grid{grid-template-columns:1.3fr 1fr 1fr 1.15fr 1.15fr;gap:28px}@media (max-width:1000px){.foot-grid{grid-template-columns:1fr 1fr}}@media (max-width:480px){.foot-grid{grid-template-columns:1fr}}
"""

# Blend 2 (Dec 23 2026), the live look. Same colors, fonts and shapes as the ESE Mental Health and Ambassadors
# sites. Blues and neutrals only; crisis red #B42318 is for the 988 bar and nothing else.
#   navy #173A63 (bars, full-width bands) · deep blue #24579A (buttons, links, photo block) · sky #8DB3E0 (on navy only)
#   mist #DCE8F6 · wash #F3F7FC (alternate sections) · warm #FCF9F3 (partner quotes only) · ink #1B2635 · slate #525E6E
BLEND2_CSS = """
:root{--navy:#173a63;--act:#24579a;--sky:#8db3e0;--pale:#c9def3;--mist:#dce8f6;--wash:#f3f7fc;--warm:#fcf9f3;--ink:#1b2635;--ink2:#525e6e;--line:#c5d3e6;--line2:#d5dee9;--red:#b42318;--d:"Outfit",Arial,sans-serif;--b:"DM Sans",Arial,sans-serif}
body{font:16px/1.65 var(--b);color:var(--ink);background:#fff;overflow-x:clip}
img{height:auto}a{color:var(--act)}a[href^="tel:"]{white-space:nowrap}
.wrap{width:min(1500px,86%)}
p{color:var(--ink2);margin:0 0 20px}p:last-child{margin-bottom:0}
h1,h2,h3,h4{font-family:var(--d);color:var(--ink);font-weight:700;letter-spacing:-.015em;margin:0;text-wrap:balance}
h1{font-weight:800;line-height:1.06}h2{font-size:clamp(29px,3.6vw,43px);line-height:1.18}h3{font-size:23px;line-height:1.25}
:focus-visible{outline:3px solid var(--act);outline-offset:3px}
.crisis :focus-visible,.topline :focus-visible,.band-sec :focus-visible,.price.hl :focus-visible{outline-color:#fff}
[id]{scroll-margin-top:100px}.skip{background:var(--ink)}
/* buttons and links */
.btn{font:600 16px/1.3 var(--d);min-height:50px;padding:12px 27px;border:1px solid var(--act);border-radius:14px;white-space:normal;text-align:center}
.btn-primary{background:var(--act);color:#fff}.btn-primary:hover{background:var(--navy);border-color:var(--navy)}
.btn-ghost{background:#fff;color:var(--navy)}.btn-ghost:hover{background:var(--mist)}
.ctas{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:26px}
.more,.video-tile,.faq-back,.back-link a{display:inline-block;align-self:flex-start;width:fit-content;color:var(--act);font-weight:600;text-decoration:none;border-bottom:1px solid currentColor;padding-bottom:4px}
.more:hover,.video-tile:hover,.faq-back:hover,.back-link a:hover{color:var(--navy);border-bottom-width:2px;padding-bottom:3px}.video-tile i{display:none}
/* top of every page */
.crisis{background:var(--red);color:#fff;font-size:14.5px}
.crisis .wrap{display:flex;gap:4px 16px;flex-wrap:wrap;justify-content:center;padding:7px 0;text-align:center}.crisis a{color:#fff;font-weight:700}
.topline{background:var(--navy);color:#fff;font-size:14px}.topline .wrap,.bar{width:90%}
.topline .wrap{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:40px;padding:6px 0;max-width:none}
.topline a{color:#fff;font-weight:600;white-space:nowrap}.topline .tl-r{display:flex;gap:20px;align-items:center}
.topline a.lang{border:1px solid #ffffff99;border-radius:999px;padding:2px 14px;text-decoration:none}.topline a.lang:hover{background:#fff;color:var(--navy)}
.site-notice{background:var(--mist);color:var(--navy);border-bottom-color:var(--line)}
header.site{position:sticky;top:0;z-index:50;background:#fff;border-bottom:1px solid var(--line2)}
.bar{position:relative;display:flex;align-items:center;justify-content:space-between;gap:20px;padding:14px 0}
.brand img{width:118px}.hdr-actions{display:flex;gap:10px;flex:none}.hdr-actions .btn{min-height:46px;padding:10px 24px;font-weight:700}
nav.main ul{gap:0 20px}nav.main a{padding:12px 0;font-size:15px;font-weight:700;color:var(--ink);white-space:nowrap;border-bottom:1px solid transparent}
nav.main a:hover,nav.main a[aria-current]{color:var(--act);border-bottom-color:var(--act)}
.menu-btn{border:1px solid var(--line);border-radius:12px;background:#fff;color:var(--navy)}
@media (max-width:1180px){.menu-btn{display:inline-flex}nav.main{position:absolute;left:-5.6%;right:-5.6%;top:100%;display:none;z-index:60;background:#fff;border-bottom:1px solid var(--line);padding:8px 5% 16px}nav.main.open{display:block}nav.main ul{flex-direction:column;padding:0}nav.main a{padding:12px 0;font-size:17px}}
/* sections */
section{padding:60px 0}.alt{background:var(--wash)}.warm{background:var(--warm)}
.sec-head{max-width:850px;margin-bottom:30px}.sec-head p{line-height:1.85;margin-top:18px}
.chip{display:block;font-size:14px;font-weight:700;color:var(--act);margin-bottom:12px}.sec-head h2{margin:0}
.split{gap:48px}.split>*{min-width:0}
.hero{background:var(--wash);padding:52px 0 78px;overflow-x:clip}.hero .split{grid-template-columns:1.02fr 1fr;gap:56px}
.hero .say{font-weight:700;font-size:20px;color:var(--act);margin:0 0 10px}.hero h1{font-size:clamp(37px,4.7vw,62px);margin:0 0 20px}.hero .lead{font-size:18px;margin:0}
.facts{list-style:none;padding:0;margin:26px 0 0;display:flex;flex-wrap:wrap;gap:6px 22px;font-weight:600;font-size:15px;color:var(--ink2)}
.facts li::before{content:"✓";content:"✓"/"";color:var(--act);margin-right:7px;font-weight:700}
.hero-pic{position:relative}.hero-pic::before{content:"";position:absolute;inset:26px -5vw -26px 34%;background:var(--act);border-radius:32px}
.hero-pic img{position:relative;width:100%;height:460px;object-fit:cover;object-position:58% center;border-radius:32px}
.page-hero{background:var(--wash);padding:52px 0 56px}.page-hero h1{font-size:clamp(35px,4.4vw,56px);max-width:19ch;margin:0 0 18px}.page-hero p{font-size:18px;max-width:62ch}
/* steps, cards, prices */
.g4.steps{gap:32px}.step{border-top:1px solid var(--line);padding-top:25px}
.step .n{display:grid;place-items:center;width:48px;height:48px;background:var(--act);color:#fff;border-radius:14px;font:700 24px/1 var(--d);margin-bottom:22px}
.step h3{margin-bottom:12px}.step p,.card p,.choice p{font-size:15px}
.grid{gap:24px}.grid>*{min-width:0}.ctas .video-tile{align-self:center}.band p+p{margin-top:14px!important}
.card,.choice{display:flex;flex-direction:column;gap:14px;background:#fff;border:1px solid var(--line2);border-radius:22px;padding:28px}
.card p,.choice p{margin:0}.card .more,.choice .more{margin-top:auto}#services .tile,#servicios .tile{display:none}
.choice{color:var(--ink);text-decoration:none}.choice:hover,a.contact-card:hover{border-color:var(--act);box-shadow:0 0 0 1px var(--act)}.choice h2{font-size:23px;line-height:1.25}
.tile{display:grid;place-items:center;flex:none;width:48px;height:48px;border-radius:14px;background:var(--mist);color:var(--navy)}.tile .ic{width:25px;height:25px}
.price{background:var(--wash);border:1px solid var(--line2);border-radius:22px;padding:28px 24px}
.price b{display:block;font:700 34px/1.3 var(--d);color:var(--navy)}.price h3{font-size:20px;color:var(--navy);margin:4px 0 8px}.price p{font-size:15px}
.price.hl{background:var(--act);border-color:var(--act)}.price.hl :is(b,h3,p){color:#fff}
.plans{max-width:850px;margin-top:26px}.plans h3{font-size:18px;margin-bottom:6px}.plans p{margin:0 0 6px}
.contact-card{display:flex;gap:16px;align-items:center;background:#fff;border:1px solid var(--line2);border-radius:22px;padding:22px 24px;color:var(--ink);text-decoration:none}
.contact-card small{display:block;font-size:14px;color:var(--ink2)}.contact-card b{font:700 19px/1.35 var(--d);overflow-wrap:anywhere}
.panel{background:var(--wash);border-radius:32px;padding:40px}.alt .panel{background:#fff;border:1px solid var(--line2)}
.ticks.cols2{display:block}.ticks li{color:var(--ink2)}.ticks li::before{background:var(--act)}
.pill-list{display:flex;flex-wrap:wrap;gap:10px;list-style:none;padding:0;margin:0}.pill-list li{background:var(--wash);border:1px solid var(--line2);border-radius:999px;padding:6px 16px;font-weight:600;color:var(--act)}
/* full-width bands */
.band-sec{background:var(--navy)}.band{display:grid;grid-template-columns:1fr 1fr;gap:32px 48px;align-items:center}
.band-sec :is(h2,p){color:#fff}.band p a{color:#fff}.band p{font-size:16px!important}.band h2+p{margin-top:16px!important}
.band-sec .btn-primary{background:#fff;color:var(--navy);border-color:#fff}.band-sec .btn-primary:hover{background:var(--mist);border-color:var(--mist)}
.band-sec .btn-ghost{background:transparent;color:#fff;border-color:var(--sky)}.band-sec .btn-ghost:hover{background:var(--act)}
.es-sec,.band-sec+.band-sec{background:var(--mist)}
.band-sec+.band-sec h2{color:var(--ink)}.band-sec+.band-sec p{color:var(--ink2)}.band-sec+.band-sec :focus-visible{outline-color:var(--act)}
.band-sec+.band-sec .btn-primary{background:var(--act);color:#fff;border-color:var(--act)}.band-sec+.band-sec .btn-primary:hover{background:var(--navy)}
.band-sec+.band-sec .btn-ghost{background:#fff;color:var(--navy);border-color:var(--act)}.band-sec+.band-sec .btn-ghost:hover{background:var(--wash)}
.es-sec{padding:45px 0}.es{display:flex;justify-content:space-between;align-items:center;gap:25px}.es p{margin:6px 0 0}.es .ctas{flex:none;flex-direction:row-reverse}
/* quotes */
.quote{margin:0;background:#fff;border:1px solid var(--line2);border-radius:22px;padding:28px}
.quote blockquote{margin:0 0 18px;line-height:1.75}.quote figcaption{font-size:15px;color:var(--ink2)}.quote figcaption b{display:block;color:var(--ink)}
/* questions */
.split:has(>.faq){grid-template-columns:.8fr 1.2fr;gap:50px}
.faq details{border-bottom:1px solid var(--line2);padding:20px 0}.faq details:first-child{padding-top:0}
.faq summary{display:list-item;list-style:disclosure-closed inside;font:600 18px/1.45 var(--d);color:var(--ink)}.faq details[open]>summary{list-style-type:disclosure-open}
.faq summary::after{display:none}.faq summary::marker{color:var(--act)}.faq details p{margin:14px 0 0;max-width:850px}
.faq-top{padding:40px 0 16px}section.faq-sec+section.faq-sec>.wrap{border-top:1px solid var(--line);padding-top:44px}section.faq-sec{padding:0 0 44px;background:#fff}section.faq-top+section.faq-sec{padding-top:44px}
.faq-h{font-size:clamp(25px,2.6vw,32px)}.faq-intro{margin:12px 0 0}.faq-intro+.btn{margin-top:20px}.faq-back{margin-top:16px;font-size:15px}
.crisis-box{border-color:var(--navy);color:var(--ink);border-radius:14px}.crisis-box a{color:var(--navy)}
.staff-note{background:var(--wash);border-color:var(--act);color:var(--ink)}
.faq-tools input{border:1px solid var(--ink2);border-radius:14px}.faq-topics a{border-color:var(--line);color:var(--navy)}.faq-topics a:hover{background:var(--mist)}
/* form pages: the dashed box a JotForm goes into */
.jotform-slot{max-width:1100px;margin:24px auto 0;padding:40px 32px;background:#fff;border:2px dashed var(--sky);border-radius:22px;text-align:center}
.jotform-slot p{max-width:680px;margin:0 auto 10px}.jotform-kicker{font-size:14px;font-weight:700;color:var(--act)}.jotform-slot h2{font-size:29px;margin:0 0 12px}
.jotform-slot .jotform-fallback{color:var(--ink);font-weight:600}.back-link{max-width:1100px;margin:0 auto}
.privacy{font-size:15px}
/* foot of every page */
footer.site{font-size:14px;color:var(--ink2);border-top:1px solid var(--line2);padding:44px 0 28px}footer.site .wrap{width:90%}footer.site p{color:var(--ink2)}
.foot-grid{display:grid;grid-template-columns:1.3fr 1fr 1.1fr 1.1fr 1.2fr;gap:36px}.foot-logo img{width:130px}
footer.site h2{font-size:16px;margin-bottom:12px}footer.site a{color:var(--navy)}footer.site ul{list-style:none;margin:0;padding:0;display:grid;gap:10px}footer.site address{font-style:normal}
.legal{margin-top:36px;padding-top:18px;border-top:1px solid var(--line2)}
@media (max-width:1000px){.foot-grid{grid-template-columns:1fr 1fr}}
@media (max-width:900px){.split,.hero .split,.split:has(>.faq),.band{grid-template-columns:minmax(0,1fr);gap:28px}.es{display:block}.es .ctas{margin-top:22px!important;justify-content:flex-end}.g3{grid-template-columns:1fr}}
@media (max-width:760px){
.wrap{width:88%}section{padding:44px 0}.bar{padding:9px 0}.brand img{width:100px}
.hero{padding:26px 0 56px}.hero .say{font-size:18px;margin-bottom:6px}.hero h1{margin-bottom:14px}.hero .lead,.page-hero p{font-size:17px}.hero-pic img{height:300px}.hero-pic::before{inset:18px -6vw -18px 34%}
.page-hero{padding:34px 0 38px}.panel{padding:26px;border-radius:24px}}
@media (max-width:640px){.foot-grid{grid-template-columns:1fr}.jotform-slot{padding:26px 18px}}
@media (max-width:560px){.crisis{font-size:13px}.crisis .wrap{padding:4px 0}.crisis .cr-long{display:none}}
@media (max-width:480px){.topline .q{display:none}main .ctas{flex-direction:column;align-items:stretch}main .es .ctas{flex-direction:column-reverse}.hdr-actions .btn{padding:10px 18px}.topline .tl-r{gap:14px}}
@media (max-width:359px){.topline .tl-link{display:none}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important}}
"""

CSS[4] = CSS[1] + """
:root{--ice:#fff8ec;--ice2:#fdecc8;--sky:#f3d9a4;--sunsoft:#fde3b0}
body{background:var(--ice)}
.topline{background:var(--ink)}
.btn-primary{background:var(--sun);color:var(--ink);box-shadow:0 6px 0 #c98f1f}.btn-primary:hover{box-shadow:0 4px 0 #c98f1f}
.hdr-actions .btn-primary:hover{background:#ffc95c}
.chip::before{background:#e58a6a}
.card .tile{background:#fdecc8;color:#9a6a0a}.card:nth-child(3n+2) .tile{background:var(--peach);color:#9b4a2c}
.price.hl{background:var(--sun);color:var(--ink)}.price.hl b,.price.hl p{color:var(--ink)}
.band{background:#e58a6a}.band p{color:#fff3ec}.band .btn-ghost{box-shadow:0 6px 0 #b9603f}.band .btn-primary{background:#fff;box-shadow:0 6px 0 #b9603f}
.quote:nth-child(2){background:var(--sun);color:var(--ink)}.quote:nth-child(2) figcaption,.quote:nth-child(2) figcaption b{color:var(--ink)}.quote:nth-child(2)::before{color:#fff}
.es{background:#fff}
.step{background:#fff}.panel .step{background:var(--ice)}
footer.site{background:#2a2118;color:#e9dccb}footer.site a{color:#e9dccb}.legal{border-color:#4a3c2c}
.video-tile i{background:#e58a6a;color:#fff}
"""
CSS[5] = CSS[1] + """
:root{--blue:#3f8f70;--blued:#2c6b52;--ice:#eef7f2;--ice2:#dcefe5;--sky:#bfe0cf;--leaf:#3a6fb5;--leafsoft:#dfecf8}
.step .n{box-shadow:0 4px 0 var(--blued)}.step:nth-child(3) .n{background:#3a6fb5;box-shadow:0 4px 0 #1f4f8f}
.card:nth-child(3n) .tile{background:#dfecf8;color:#1f4f8f}
.news small{color:#3a6fb5}
footer.site{background:#123a2d;color:#cfe5da}footer.site a{color:#cfe5da}.legal{border-color:#24533f}
.ticks li::before{background:var(--blue)}
"""
CSS[6] = CSS[1] + """
.hero{padding:24px 0 80px}
.hero-photo{position:relative}
.hero-photo .blob{border-radius:44% 56% 52% 48% / 46% 44% 56% 54%;overflow:hidden;aspect-ratio:1/1;box-shadow:0 30px 60px -30px rgba(21,34,56,.45);border:10px solid #fff}
.hero-photo .blob img{width:100%;height:100%;object-fit:cover;object-position:62% center}
.hero-photo .dot{position:absolute;right:4%;top:-2%;width:90px;height:90px;border-radius:50%;background:var(--sun);z-index:-1}
.hero-photo .dot2{position:absolute;left:-4%;bottom:6%;width:60px;height:60px;border-radius:18px;background:var(--leaf);transform:rotate(18deg);z-index:-1}
.fcard{position:absolute;background:#fff;border-radius:18px;padding:12px 16px;display:flex;gap:12px;align-items:center;box-shadow:0 18px 36px -18px rgba(21,34,56,.45);font-family:var(--d)}
.fcard i{width:42px;height:42px;border-radius:12px;display:grid;place-items:center}
.fcard b{display:block;font-size:1rem}.fcard small{color:var(--ink2);font-family:var(--b)}
.fcard.a{left:-6%;top:12%}.fcard.a i{background:var(--sunsoft);color:#9a6a0a}
.fcard.b{right:-4%;bottom:10%}.fcard.b i{background:var(--leafsoft);color:#2f6e55}
@media (max-width:900px){.hero-photo{max-width:440px;margin:0 auto}.fcard.a{left:0}.fcard.b{right:0}}
.steps .step{background:#fff;border:2px solid var(--ice2)}
.quote:nth-child(2){background:#fff;color:var(--ink)}.quote:nth-child(2) figcaption{color:var(--ink2)}.quote:nth-child(2) figcaption b{color:var(--ink)}
.quote{border:2px solid var(--ice2)}
"""

NAV = [("index.html", "Home"), ("care.html", "Our Care"), ("schools.html", "For Schools"), ("business.html", "For Businesses"),
       ("forms/index.html", "Forms"), ("about-us/index.html", "About Us"), ("faq.html", "FAQ"), ("support.html", "Support & Pay")]
# Spanish pages live under es/ and link only to each other (plus outside sites).
NAV_ES = [("es/index.html", "Inicio"), ("es/care/index.html", "Atención"), ("es/schools/index.html", "Escuelas"),
          ("es/business/index.html", "Empresas"), ("es/forms/index.html", "Formularios"), ("es/about-us/index.html", "Quiénes somos"),
          ("es/faq/index.html", "Preguntas"), ("es/support/index.html", "Ayuda y pagos")]
# Every English page and its Spanish twin (language switch + hreflang).
TWINS = {"index.html": "es/index.html", "care.html": "es/care/index.html", "schools.html": "es/schools/index.html",
         "business.html": "es/business/index.html", "start.html": "es/start/index.html", "support.html": "es/support/index.html",
         "faq.html": "es/faq/index.html", "about-us/index.html": "es/about-us/index.html", "contact/index.html": "es/contact/index.html",
         "forms/index.html": "es/forms/index.html", "request-a-demo/index.html": "es/request-a-demo/index.html"}
for _k in ("visit", "employee", "otherforms", "supportform", "quickpay"):
    TWINS[P[_k]] = "es/" + P[_k]
TWINS_BACK = {v: k for k, v in TWINS.items()}


def twin(cur):
    return TWINS.get(cur) or TWINS_BACK.get(cur) or ("index.html" if cur.startswith("es/") else "es/index.html")


def nav_current(h, cur):
    """The menu item for this page: the page itself, or Forms for any page under forms/."""
    return h == cur or (h.endswith("forms/index.html") and cur.startswith(h[:-len("index.html")]))


# ---------------------------------------------------------------- shared pieces
def header(look, cur, lang="en"):
    lk = LOOKS[look]
    es = lang == "es"
    items = "".join(
        f'<li><a href="{h}"{" aria-current=page" if nav_current(h, cur) else ""}>{t}</a></li>' for h, t in (NAV_ES if es else NAV))
    other = twin(cur)
    if es:
        top = (f'<span><span class="q">Llame al </span><a href="{tel(PHONE)}"{ed("phone-main", "Main phone (top bar and footer)", "phone")}>{PHONE}</a></span>'
               f'<span class="tl-r">{a(L["portal"], "Portal del paciente", "tl-link")}<a class="lang" href="{other}" hreflang="en" lang="en">English</a></span>')
        home, home_alt, start, menu, skip = "es/index.html", "Inicio de ESE Telehealth", ("es/start/index.html", "Reservar consulta"), "Menú", "Saltar al contenido"
        crisis = ('<div class="crisis" role="region" aria-label="Ayuda en una crisis"><div class="wrap"><span>¿En una crisis? Llame o envíe un mensaje de texto al <a href="tel:988">988</a>'
                  '<span class="cr-long"> (Línea de Prevención del Suicidio y Crisis)</span>, a cualquier hora.</span><span>En una emergencia, llame al <a href="tel:911">911</a>.</span></div></div>')
    else:
        top = (f'<span><span class="q">Call </span><a href="{tel(PHONE)}"{ed("phone-main", "Main phone (top bar and footer)", "phone")}>{PHONE}</a></span>'
               f'<span class="tl-r">{a(L["portal"], "Patient Portal", "tl-link")}<a class="lang" href="{other}" hreflang="es" lang="es">Español</a></span>')
        home, home_alt, start, menu, skip = "index.html", "ESE Telehealth home", ("start.html", "Book a visit"), "Menu", "Skip to content"
        crisis = ('<div class="crisis" role="region" aria-label="Crisis help"><div class="wrap"><span>In a crisis? Call or text <a href="tel:988">988</a>'
                  '<span class="cr-long"> (Suicide &amp; Crisis Lifeline)</span>, any time.</span><span>In an emergency, call <a href="tel:911">911</a>.</span></div></div>')
    return f"""<a class="skip" href="#main">{skip}</a>
{crisis}
<div class="topline" role="region" aria-label="{'Contacto rápido' if es else 'Quick contact'}"><div class="wrap">{top}</div></div>
<div class="site-notice" role="region" aria-label="{'Aviso' if es else 'Notice'}"{ed("notice", "Notice banner at the top of every page (leave empty to hide)", "notice")} hidden></div>
<header class="site"><div class="wrap bar">
<a class="brand" href="{home}"><img src="assets/{lk['logo']}" alt="{home_alt}" width="800" height="382"></a>
<nav class="main" id="nav" aria-label="{'Principal' if es else 'Main'}"><ul>{items}</ul></nav>
<div class="hdr-actions"><a class="btn btn-primary" href="{start[0]}">{start[1]}</a>
<button class="menu-btn" aria-expanded="false" aria-controls="nav" aria-label="{menu}" onclick="var n=document.getElementById('nav');n.classList.toggle('open');this.setAttribute('aria-expanded',n.classList.contains('open'))">{icon('menu')}</button></div>
</div></header>"""


def footer(look, lang="en"):
    lk = LOOKS[look]
    contact = (f'<li><a href="{tel(PHONE)}"{ed("phone-main", "Main phone (top bar and footer)", "phone")}>{PHONE}</a></li>'
               f'<li><a href="{tel(PHONE_VISIT)}"{ed("phone-visit", "Visit and billing questions phone", "phone")}>{PHONE_VISIT}</a></li>'
               f'<li>Fax {FAX}</li><li><a href="mailto:{EMAIL}"{ed("email", "Contact email", "email")}>{EMAIL}</a></li>')
    if lang == "es":
        cols = f"""<div><h2>Pacientes</h2><ul><li><a href="es/start/index.html">Reservar una consulta</a></li><li><a href="es/forms/index.html">Formularios</a></li><li>{a(L['portal'], 'Portal del paciente')}</li><li><a href="es/{P['quickpay']}">Pagar una factura (Quick Pay)</a></li><li><a href="es/faq/index.html">Preguntas frecuentes</a></li><li><a href="index.html" hreflang="en" lang="en">English</a></li></ul></div>
<div><h2>ESE Telehealth</h2><ul><li><a href="es/schools/index.html">Telesalud para escuelas</a></li><li><a href="es/business/index.html">Telesalud para empresas</a></li><li><a href="es/request-a-demo/index.html">Solicitar una demostración</a></li><li><a href="es/about-us/index.html">Quiénes somos</a></li><li><a href="es/contact/index.html">Contacto</a></li><li>{a(L['mh_es'], 'ESE Mental Health en español')}</li></ul></div>
<div><h2>Contacto</h2><ul>{contact}</ul></div>
<div><h2>Visítenos o escríbanos</h2><address>Oficina: {OFFICE[0]}<br>{OFFICE[1]}, {OFFICE[2]} {OFFICE[3]}<br><br>Correo postal: {MAIL[0]}<br>{MAIL[1]}, {MAIL[2]} {MAIL[3]}</address><p style="margin:10px 0 0">Horario de oficina: {hours_span("es")}</p></div>"""
        tag = TAGLINE_ES
        sister = f'ESE Telehealth es la práctica médica de ESE. Para terapia, visite nuestra práctica hermana {a(L["mh_es"], "ESE Mental Health")}.'
        legal = '© 2026 ESE Telehealth. Todos los derechos reservados. En una crisis, llame o envíe un mensaje de texto al <a href="tel:988">988</a>. Si cree que tiene una emergencia médica, llame al <a href="tel:911">911</a>.'
    else:
        cols = f"""<div><h2>Patients</h2><ul><li><a href="start.html">Book a visit</a></li><li><a href="forms/index.html">Forms</a></li><li>{a(L['portal'], 'Patient Portal')}</li><li><a href="{P['quickpay']}">Quick Pay</a></li><li><a href="faq.html">FAQ</a></li><li><a href="es/index.html" hreflang="es" lang="es">En español</a></li></ul></div>
<div><h2>ESE Telehealth</h2><ul><li><a href="schools.html">Telehealth for Schools</a></li><li><a href="business.html">Telehealth for Businesses</a></li><li><a href="{P['demo']}">Request a demo</a></li><li><a href="{P['about']}">About us</a></li><li><a href="{P['contact']}">Contact us</a></li><li>{a(L['mh'], 'ESE Mental Health')}</li></ul></div>
<div><h2>Contact</h2><ul>{contact}</ul></div>
<div><h2>Visit or write</h2><address>Office: {OFFICE[0]}<br>{OFFICE[1]}, {OFFICE[2]} {OFFICE[3]}<br><br>Mail: {MAIL[0]}<br>{MAIL[1]}, {MAIL[2]} {MAIL[3]}</address><p style="margin:10px 0 0">Office hours: {hours_span()}</p></div>"""
        tag = TAGLINE
        sister = f'ESE Telehealth is the medical practice of ESE. For therapy, see our sister practice {a(L["mh"], "ESE Mental Health")}.'
        legal = '© 2026 ESE Telehealth. All rights reserved. In a crisis, call or text <a href="tel:988">988</a>. If you think you\'re having a medical emergency, call <a href="tel:911">911</a>.'
    return f"""<footer class="site"><div class="wrap">
<div class="foot-grid">
<div><span class="foot-logo"><img src="assets/{lk['logo']}" alt="ESE Telehealth" width="800" height="382"></span><p style="margin:16px 0 0;max-width:30ch">{tag}</p><p style="margin:10px 0 0;max-width:34ch">{sister}</p></div>
{cols}
</div>
<div class="legal">{legal}</div>
</div></footer>
"""


# ---------------------------------------------------------------- search & AI
LIVE_LOOK = 7                       # Blend 2, picked Dec 23 2026 (Look 1, Schoolhouse, until then)
SITE_URL = "https://www.esetelehealth.com"
# True while the site is only on the staging Worker: tells search engines and AI crawlers to stay
# away (meta tag, X-Robots-Tag header, robots.txt). Set to False at launch and rebuild.
STAGING = True



def url_of(key):
    """Site path of a page key: index.html -> /, care.html -> /care, forms/visit/index.html -> /forms/visit/."""
    if key == "index.html":
        return "/"
    if key.endswith("/index.html"):
        return "/" + key[:-len("index.html")]
    if key.endswith(".html"):
        return "/" + key[:-5]
    return "/" + key


# Extra FAQ code for pages that show questions (set when the page is built).
PAGE_FAQ = {}

OPEN_HOURS = {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
              "opens": "08:00", "closes": "17:00"}   # = HOURS (Eastern time)

ORG = {
    "@context": "https://schema.org",
    "@type": "MedicalClinic",
    "@id": SITE_URL + "/#org",
    "name": "ESE Telehealth",
    "url": SITE_URL + "/",
    "logo": SITE_URL + "/assets/logo.png",
    "image": SITE_URL + "/assets/hero.jpg",
    "description": "Virtual healthcare in Georgia: video visits with board-certified nurse practitioners, supervised by physicians, for acute care, family medicine, and wellness, plus telehealth programs for schools and businesses.",
    "slogan": TAGLINE,
    "telephone": "+1-" + PHONE,
    "faxNumber": "+1-" + FAX,
    "email": EMAIL,
    "address": [
        {"@type": "PostalAddress", "name": "Office", "streetAddress": OFFICE[0], "addressLocality": OFFICE[1], "addressRegion": OFFICE[2], "postalCode": OFFICE[3], "addressCountry": "US"},
        {"@type": "PostalAddress", "name": "Mailing address", "streetAddress": MAIL[0], "addressLocality": MAIL[1], "addressRegion": MAIL[2], "postalCode": MAIL[3], "addressCountry": "US"},
    ],
    "openingHoursSpecification": [OPEN_HOURS],
    "priceRange": "$45–$65",
    "areaServed": {"@type": "State", "name": "Georgia"},
    "availableLanguage": ["English", "Spanish"],
    "medicalSpecialty": ["PrimaryCare"],
    "isAcceptedPaymentMethod": "Most major health insurance plans (the patient pays the copay), or a flat rate of $65 for the first visit and $45 for later visits",
    "contactPoint": [
        {"@type": "ContactPoint", "telephone": "+1-" + PHONE, "contactType": "customer service", "areaServed": "US-GA", "availableLanguage": ["English", "Spanish"]},
        {"@type": "ContactPoint", "telephone": "+1-" + PHONE_VISIT, "contactType": "customer support", "description": "Support and questions about a visit", "areaServed": "US-GA", "hoursAvailable": OPEN_HOURS},
    ],
    "sameAs": [L["mh"]],
}


def jsonld(obj):
    import json
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def faq_ld(items, lang="en"):
    return {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": lang,
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in items]}


# ---------------------------------------------------------------- "Help & FAQ" button and panel (every page)
# Erin's crisis answer, word for word from the ESE Mental Health FAQ ("What should I do in a crisis or emergency?" and its
# Spanish twin; John, Dec 23). Shown in the FAQ's crisis box, at the top of its crisis section ({CRISIS_ANSWER}) and in
# the panel. Settled wording: don't rewrite it.
CRISIS_BOX = {
    "en": 'If someone is in immediate danger, call <a href="tel:911">911</a>. For the 988 Suicide &amp; Crisis Lifeline, call or text <a href="tel:988">988</a>, any time, day or night. ESE is not an emergency service.',
    "es": 'Si alguien está en peligro inmediato, llame al <a href="tel:911">911</a>. Para la Línea 988 de Prevención del Suicidio y Crisis, llame o envíe un mensaje de texto al <a href="tel:988">988</a>, a cualquier hora del día o de la noche. ESE no es un servicio de emergencias.',
}
# FAQ topic → (first choice in the panel, page or phone for the button under an answer, its label), English and Spanish.
# Every topic on the FAQ pages needs a line here; the build stops if one is missing.
def _help_topics(lang):
    t = lambda en, sp: sp if lang == "es" else en
    call = (tel(PHONE_VISIT), t("Call", "Llame al") + f" {PHONE_VISIT}")
    visit = (t("start.html", "es/start/index.html"), t("Book a visit", "Reservar una consulta"))
    start, appt = t("Becoming a patient", "Cómo ser paciente"), t("My appointment", "Mi cita")
    meds, mental = t("Medicine and refills", "Medicamentos y resurtidos"), t("Mental health care", "Atención de salud mental")
    kids, papers = t("Children and school", "Niños y escuela"), t("Records, privacy and leaving care", "Expedientes, privacidad y fin de la atención")
    return {
        "new-patients": (start, *visit), "about": (start, *visit),
        "billing": (t("Paying for care", "Costos y pagos"), *call),
        "appointments": (appt, *call), "telehealth": (appt, *call),
        "refills": (meds, *call), "medication": (meds, *call), "controlled": (meds, *call),
        "evaluations": (mental, *visit), "therapy": (mental, *visit),
        "children": (kids, *visit),
        "school": (kids, t("schools.html", "es/schools/index.html"), t("Telehealth for schools", "Telesalud para escuelas")),
        "records": (papers, *call), "privacy": (papers, *call), "leaving": (papers, *call),
        "crisis": (t("Crisis & emergencies", "Crisis y emergencias"), "", ""),
    }


HELP_TOPICS = {lang: _help_topics(lang) for lang in ("en", "es")}


def help_attrs(key, title, lang="en"):
    group, to, label = HELP_TOPICS[lang][key]
    return (f' data-help-topic="{E(title)}" data-help-group="{E(group)}"'
            + (f' data-help-next="{to}|{E(label)}"' if to else "") + (" data-help-crisis" if key == "crisis" else ""))


def asset_v(name):
    """Short content stamp, so a new version loads at once (/assets/* is cached for a week)."""
    import hashlib
    return hashlib.sha256((SRC / name).read_bytes()).hexdigest()[:8]


def help_panel(cur, lang="en"):
    """Tap a topic or search, land on the FAQ's own answer (source/help-faq.js reads the FAQ page). No AI, nothing saved."""
    t = lambda en, sp: sp if lang == "es" else en
    faq_page = "es/faq/index.html" if lang == "es" else "faq.html"
    here = cur == faq_page
    name = t("Help &amp; FAQ", "Ayuda y preguntas")
    src = "" if here else f' data-src="{faq_page}"'
    return f"""<a class="hf-open" href="{'#main' if here else faq_page}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16v11H10l-5 4v-4H4z"/><path d="M9.8 9a2.2 2.2 0 1 1 3 2c-.6.3-.8.6-.8 1.1M12 14h.01"/></svg>{name}</a>
<dialog class="hf" id="helpFaq" aria-labelledby="hfTitle"{src}>
<div class="hf-top"><h2 id="hfTitle">{name}</h2><button class="hf-close" type="button" aria-label="{t('Close', 'Cerrar')}"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>
<p class="hf-note">{t('General info only. Please do not type personal, student, or health details.', 'Solo información general. Por favor, no escriba datos personales, de estudiantes ni de salud.')}</p>
<div class="hf-crisis"><p>{CRISIS_BOX[lang]}</p></div>
<div class="hf-body"></div>
<div class="hf-foot"><p>{t('Still need help? Call', '¿Todavía necesita ayuda? Llame al')} <a href="{tel(PHONE_VISIT)}" data-hf-from="phone-visit">{PHONE_VISIT}</a> {t('or email', 'o escriba a')} <a href="mailto:{EMAIL}" data-hf-from="email">{EMAIL}</a>.</p><p>{t('Nothing you type here is saved or sent.', 'Nada de lo que escriba aquí se guarda ni se envía.')}</p></div>
</dialog>"""


def page(look, cur, title, desc, body, lang="en", faq=None):
    lk = LOOKS[look]
    url = SITE_URL + url_of(cur)
    ld = [ORG]
    if faq:
        ld.append(faq_ld(faq, lang))
    home = "es/index.html" if lang == "es" else "index.html"
    if cur not in ("index.html", "es/index.html", "404.html"):
        crumbs = [("Inicio" if lang == "es" else "Home", SITE_URL + url_of(home))]
        hub = ("es/" if lang == "es" else "") + "forms/index.html"
        if cur.startswith(hub[:-len("index.html")]) and cur != hub:
            crumbs.append(("Formularios" if lang == "es" else "Forms", SITE_URL + url_of(hub)))
        crumbs.append((title.split(" | ")[0], url))
        ld.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": n, "name": nm, "item": u} for n, (nm, u) in enumerate(crumbs, 1)]})
    robots = '<meta name="robots" content="noindex, nofollow">\n' if STAGING else ""
    alternates = ""
    if cur in TWINS or cur in TWINS_BACK:   # every page and its twin in the other language point at each other
        en, es_ = (cur, TWINS[cur]) if cur in TWINS else (TWINS_BACK[cur], cur)
        alternates = (f'\n<link rel="alternate" hreflang="en" href="{SITE_URL}{url_of(en)}">'
                      f'\n<link rel="alternate" hreflang="es" href="{SITE_URL}{url_of(es_)}">'
                      f'\n<link rel="alternate" hreflang="x-default" href="{SITE_URL}{url_of(en)}">')
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{robots}<link rel="canonical" href="{url}">{alternates}
<meta property="og:type" content="website"><meta property="og:site_name" content="ESE Telehealth">{'<meta property="og:locale" content="es_US">' if lang == "es" else ""}
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE_URL}/assets/hero.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="807"><meta property="og:image:alt" content="{'Un estudiante en una consulta por video en una computadora portátil' if lang == 'es' else 'A student joining a video visit on a laptop'}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{E(title)}"><meta name="twitter:description" content="{E(desc)}"><meta name="twitter:image" content="{SITE_URL}/assets/hero.jpg">
<meta name="theme-color" content="#173A63">
<link rel="icon" href="assets/logo.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{lk['fonts']}&display=swap" rel="stylesheet">
<link rel="stylesheet" href="assets/help-faq.css?v={asset_v('help-faq.css')}">
<script src="assets/help-faq.js?v={asset_v('help-faq.js')}" defer></script>
<link rel="stylesheet" href="site.css">
{''.join(jsonld(x) for x in ld)}
</head>
<body>
{header(look, cur, lang)}
<main id="main">
{body}
</main>
{footer(look, lang)}
{help_panel(cur, lang)}
</body>
</html>
"""


def sec_head(chip, title, text="", center=False):
    c = " center" if center else ""
    p = f"<p>{text}</p>" if text else ""
    return f'<div class="sec-head{c}"><span class="chip">{chip}</span><h2>{title}</h2>{p}</div>'


def steps_html():
    return '<div class="grid g4 steps">' + "".join(
        f'<div class="step"><div class="n">{"0" if False else ""}{i}</div><h3>{E(t)}</h3><p>{E(d)}</p></div>'
        for i, (t, d) in enumerate(STEPS, 1)) + "</div>"


def cards(items, cols="g3"):
    out = []
    for it in items:
        ico, t, d = it[0], it[1], it[2]
        link = it[3] if len(it) > 3 else None
        more = ""
        if link:
            label = "Visit ESE Mental Health" if ext(link) else it[4] if len(it) > 4 else "Learn more"
            more = a(link, label, "more", "arrow")
        out.append(f'<div class="card"><span class="tile">{icon(ico)}</span><h3>{E(t)}</h3><p>{E(d)}</p>{more}</div>')
    return f'<div class="grid {cols}">' + "".join(out) + "</div>"


def prices_html():
    return '<div class="grid g3 prices">' + "".join(
        f'<div class="price{" hl" if i == 0 else ""}"><b>{E(n)}</b><h3>{E(t)}</h3><p>{E(d)}</p></div>'
        for i, (n, t, d) in enumerate(PRICES)) + "</div>"


def quotes_html():
    return '<div class="grid g3">' + "".join(
        f'<figure class="quote"><blockquote>{E(q)}</blockquote><figcaption><b>{E(n)}</b>{E(r)}</figcaption></figure>'
        for q, n, r in QUOTES) + "</div>"


def news_html():
    return '<div class="grid g4">' + "".join(
        f'<a class="news" href="{u}" target="_blank" rel="noopener"><small>{E(c)}</small><h3>{E(t)}</h3><span>{E(d)}</span></a>'
        for c, t, d, u in NEWS) + "</div>"


def faq_html(items, open_first=False):
    return '<div class="faq">' + "".join(
        f'<details{" open" if open_first and i == 0 else ""}><summary>{E(q)}</summary><p{ed(faq_key(q), "FAQ answer: " + q, "long")}>{E(ans)}</p></details>'
        for i, (q, ans) in enumerate(items)) + "</div>"


def es_band():
    return f"""<section class="es-sec flush"><div class="wrap"><div class="es" lang="es">
<div><h2>¿Prefiere español?</h2><p>Lea nuestra página en español, o complete los formularios en español y nuestro equipo lo llamará.</p></div>
<div class="ctas" style="margin-top:0"><a class="btn btn-ghost" href="es/index.html" hreflang="es">Página en español</a>{a(P['es_visit'], 'Completar formularios en español', 'btn btn-primary', 'arrow')}</div>
</div></div></section>"""


def cta_band(title, text, primary, secondary=None):
    sec = a(secondary[0], secondary[1], "btn btn-ghost") if secondary else ""
    p_href, p_text = primary
    prim = a(p_href, p_text, "btn btn-primary", "arrow") if ext(p_href) else f'<a class="btn btn-primary" href="{p_href}">{E(p_text)}{icon("arrow")}</a>'
    return f"""<section class="band-sec"><div class="wrap"><div class="band">
<div><h2>{title}</h2><p style="font-size:1.1rem;margin:.6em 0 0">{text}</p></div>
<div class="ctas" style="margin-top:0">{prim}{sec}</div>
</div></div></section>"""


def video_tile(url, text):
    return f'<a class="video-tile" href="{url}" target="_blank" rel="noopener"><i>{icon("play")}</i>{E(text)}</a>'


# ---------------------------------------------------------------- heroes
def hero_illustration():
    # school + video-visit window + pulse line, in the Mental Health mockup's palette
    return """<svg viewBox="0 0 560 470" role="img" aria-label="A school with a video visit window showing a nurse practitioner">
<ellipse cx="300" cy="250" rx="260" ry="210" fill="#dfecf8"/>
<circle cx="470" cy="80" r="34" fill="#fdf1d8"/><circle cx="470" cy="80" r="18" fill="#f5b942"/>
<path d="M40 410h480" stroke="#c9def3" stroke-width="6" stroke-linecap="round"/>
<g><rect x="70" y="230" width="210" height="180" rx="10" fill="#fff"/><path d="M55 240 175 160l120 80" fill="none" stroke="#1f4f8f" stroke-width="16" stroke-linejoin="round" stroke-linecap="round"/>
<rect x="150" y="330" width="50" height="80" rx="6" fill="#3a6fb5"/><rect x="95" y="265" width="42" height="40" rx="6" fill="#c9def3"/><rect x="213" y="265" width="42" height="40" rx="6" fill="#c9def3"/>
<path d="M175 160v-38" stroke="#1f4f8f" stroke-width="5"/><path d="M175 122h34l-8 10 8 10h-34z" fill="#f5b942"/></g>
<g transform="translate(285 110)"><rect width="230" height="170" rx="20" fill="#3a6fb5"/><rect x="12" y="12" width="206" height="120" rx="12" fill="#eef5fb"/>
<circle cx="115" cy="58" r="24" fill="#f6dccd"/><path d="M91 50c0-18 48-18 48 0-6-8-42-8-48 0z" fill="#152238"/><path d="M70 132c4-30 22-42 45-42s41 12 45 42z" fill="#fff"/><path d="M100 96c0 20 30 20 30 0" fill="none" stroke="#4f9d7e" stroke-width="4" stroke-linecap="round"/><circle cx="130" cy="112" r="5" fill="#4f9d7e"/>
<circle cx="90" cy="151" r="9" fill="#e58a6a"/><circle cx="115" cy="151" r="9" fill="#fff"/><circle cx="140" cy="151" r="9" fill="#fff"/></g>
<path d="M300 330h50l14-30 20 60 16-46 12 16h60" fill="none" stroke="#4f9d7e" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
<g transform="translate(402 300)"><rect width="110" height="50" rx="14" fill="#fff"/><circle cx="24" cy="25" r="11" fill="#e2f2ea"/><path d="m19 25 4 4 7-8" stroke="#4f9d7e" stroke-width="3" fill="none" stroke-linecap="round"/><rect x="44" y="16" width="52" height="7" rx="3.5" fill="#c9def3"/><rect x="44" y="29" width="34" height="7" rx="3.5" fill="#dfecf8"/></g>
<g transform="translate(36 40)"><rect width="134" height="56" rx="16" fill="#fff"/><circle cx="28" cy="28" r="14" fill="#fdf1d8"/><path d="M28 20v9l6 4" stroke="#9a6a0a" stroke-width="3" fill="none" stroke-linecap="round"/><text x="52" y="25" font-family="Outfit,sans-serif" font-weight="700" font-size="13" fill="#152238">Call back</text><text x="52" y="42" font-family="DM Sans,sans-serif" font-size="12" fill="#4b5b72">under 10 min</text></g>
</svg>"""


def blend_hero(say, h1, lead, ctas, facts, alt):
    """Blend 2 home page hero (English and Spanish): tagline, headline, two buttons, three facts, photo on a blue block."""
    return f"""<section class="hero"><div class="wrap split">
<div><p class="say">{say}</p><h1>{h1}</h1><p class="lead">{lead}</p>
<div class="ctas">{ctas}</div>
<ul class="facts">{''.join(f'<li>{f}</li>' for f in facts)}</ul></div>
<div class="hero-pic"><img src="assets/hero.jpg" alt="{alt}" width="1200" height="807"></div>
</div></section>
"""


def hero(look):
    kind = LOOKS[look]["hero"]
    if kind == "blend":
        return blend_hero(TAGLINE, "Feel better, faster, from anywhere.",
                          "See a board-certified nurse practitioner by video from your phone, tablet or computer. $65 first visit, $45 after that, or your insurance copay.",
                          f'<a class="btn btn-primary" href="start.html">Book a visit</a>{a(P["es_visit"], "Formularios en español", "btn btn-ghost")}',
                          ["100% HIPAA compliant", "Sick visits in about 2 hours", "Insurance or flat rate"], "A student joining a video visit on a laptop")
    badges = (f'<div class="badges"><span>{icon("shield")}100% HIPAA compliant</span><span>{icon("clock")}Sick visits in about 2 hours</span><span>{icon("card")}Insurance or flat rate</span></div>'
              f'<p class="privacy">{PRIVACY}</p>')
    lead = "Skip the trip to the doctor's office. See a board-certified nurse practitioner by video from your phone, tablet or computer, for everyday illness, checkups and more."
    ctas = f'<div class="ctas"><a class="btn btn-primary" href="start.html">Book a visit{icon("arrow")}</a>{a(P["es_visit"], "Formularios en español", "btn btn-ghost")}</div>'
    if kind == "illustration":
        art = hero_illustration()
        for a_, b_ in LOOKS[look].get("svg", {}).items():
            art = art.replace(a_, b_)
        return f"""<section class="hero"><div class="wrap split">
<div><span class="chip">Virtual healthcare in Georgia</span><h1>Feel better, faster, <span class="u">from anywhere.</span></h1><p class="lead">{lead}</p>{ctas}{badges}</div>
<div class="hero-art">{art}</div>
</div></section>"""
    if kind == "photo-round":
        return f"""<section class="hero"><div class="wrap split">
<div><span class="chip">Simple, affordable, accessible</span><h1>Skip the waiting room. <span class="u">Feel better faster.</span></h1><p class="lead">{lead}</p>{ctas}{badges}</div>
<div class="hero-photo"><span class="dot"></span><span class="dot2"></span><div class="blob"><img src="assets/hero.jpg" alt="A student joining a video visit on a laptop" width="1200" height="807"></div>
<div class="fcard a"><i>{icon("phone")}</i><span><b>We call you back</b><small>usually in under 10 minutes</small></span></div>
<div class="fcard b"><i>{icon("steth")}</i><span><b>$65 first visit</b><small>then $45, or your copay</small></span></div></div>
</div></section>"""
    if kind == "photo":
        return f"""<section class="hero"><div class="wrap split">
<div class="hero-copy"><span class="chip">Simple, affordable, accessible</span><h1>Quality care, <em>on any device.</em></h1><p class="lead">{lead}</p>{ctas}{badges}</div>
<div class="hero-photo"><img src="assets/hero.jpg" alt="A student joining a video visit on a laptop" width="1200" height="807">
<div class="float-card"><i>{icon("phone")}</i><div><b>We call you back</b><small>usually in under 10 minutes</small></div></div></div>
</div></section>
<section class="stats"><div class="wrap grid g4">
<div class="stat"><b>&lt; 10 min</b><span>to your first phone call</span></div>
<div class="stat"><b>~2 hours</b><span>from that call to a sick visit</span></div>
<div class="stat"><b>$45</b><span>flat rate after your first visit</span></div>
<div class="stat"><b>100%</b><span>HIPAA compliant</span></div>
</div></section>"""
    return f"""<section class="hero"><div class="wrap split">
<div style="padding-bottom:40px"><span class="chip">Telehealth for Georgia</span><h1>Feel better <em>without</em> the trip.</h1><p class="lead">{lead}</p>
<div class="ctas"><a class="btn btn-primary" href="start.html">Get Started{icon("arrow")}</a>{video_tile(L['video'], 'Watch the 1-minute video')}</div>{badges}</div>
<div class="hero-art"><div class="frame"><img src="assets/hero.jpg" alt="A student joining a video visit on a laptop" width="1200" height="807"></div><div class="sticker"><span><b>$45</b>visits after your first</span></div></div>
</div>
<svg class="pulse" viewBox="0 0 1200 90" preserveAspectRatio="none" aria-hidden="true"><path d="M0 70h420l24-46 30 64 24-50 18 32h684" fill="none" stroke="currentColor" stroke-width="3"/></svg>
</section>"""


# ---------------------------------------------------------------- pages
def home(look):
    dark = " dark" if look == 3 else ""
    alt = ' class="alt"' if look in (2, 7) else (' class="white"' if look == 3 else "")
    how_wrap_open = '<div class="panel">' if fam(look) == 1 else ""
    how_wrap_close = "</div>" if fam(look) == 1 else ""
    body = hero(look)
    body += f"""<section id="how"><div class="wrap">{how_wrap_open}
{sec_head('How it works', 'Getting started is simple.', 'Easy access to quality healthcare in four steps.')}
{steps_html()}
<div class="ctas" style="margin-top:36px"><a class="btn btn-primary" href="start.html">Book a visit{icon('arrow')}</a>{video_tile(L['video'], 'Watch our 1-minute explainer')}</div>
{how_wrap_close}</div></section>
<section class="pricing{dark}" id="prices"><div class="wrap">
{sec_head('Pricing', 'Simple, honest pricing.', 'Two ways to pay. Choose what works for you.')}
{prices_html()}
<div class="plans"><h3>Insurance plans we take</h3><p{ed("insurance-plans", "Insurance plans we take (ESE Telehealth list)", "long")}>We work with most major insurance plans. Call {PHONE_VISIT} and we will check whether we are in network with your plan.</p>
<p>Need help with a copay? ESE has a copay assistance program. Ask our team when you call.</p></div>
<p style="margin:22px 0 0">Have a bill? {a(P['quickpay'], 'Pay it online with Quick Pay', 'more', 'arrow')}</p>
</div></section>
<section{alt} id="services"><div class="wrap">
{sec_head('Our services', 'Care for everyday life.', 'From general medical issues and acute care to mental health and therapy, our certified team helps you from wherever you are most comfortable.')}
{cards(SERVICES)}
</div></section>
{cta_band('Looking for ESE Telehealth for your school?', 'We put a nurse practitioner a video call away from your school nurse, with the equipment, training and support to run it.' + (f'</p><p>{PRIVACY}' if look == 7 else ''), ('schools.html', 'How we help schools'), (P['demo'], 'Request a demo'))}
<section class="warm flush"><div class="wrap">
{sec_head('From our partners', 'What schools say.', '', center=look != 7)}
{quotes_html()}
</div></section>
<section{alt if look != 7 else ""}><div class="wrap">
<div class="split" style="align-items:start">
<div>{sec_head('Questions', 'Frequently asked questions.', 'Quick answers for patients and parents.')}<a class="btn btn-ghost" href="faq.html">See all questions</a></div>
{faq_html(HOME_FAQ, open_first=True)}
</div></div></section>
{es_band()}"""
    return page(look, "index.html", "ESE Telehealth | Simple, affordable, accessible telehealth in Georgia",
                "See a board-certified nurse practitioner by video from any device. Flat-rate or insurance. Serving families, schools and businesses across Georgia.", body, faq=HOME_FAQ)


def page_hero(chip, title, text):
    return f'<section class="page-hero"><div class="wrap"><span class="chip">{chip}</span><h1>{title}</h1><p>{text}</p></div></section>'


def care(look):
    alt = ' class="alt"' if look in (2, 7) else (' class="white"' if look == 3 else "")
    body = page_hero("Acute care & family medicine", "Care for what's bothering you today, and every day after.",
                     "Have an issue you would normally run to the doctor's office for? Stay home and see our practitioners on your phone or laptop. No phone or laptop? We can take care of you with a simple phone call.")
    body += f"""<section id="acute"><div class="wrap split" style="align-items:start">
<div><span class="chip">Acute care</span><h2 style="margin:14px 0 16px">Fever, aches and pains?</h2>
<p class="section-text">These are just a sample of the routine health problems we treat by telehealth. A U.S. board-certified nurse practitioner sees you 1-on-1 and prescribes medication as needed, sent to the local pharmacy of your choice.</p>
<div class="ctas"><a class="btn btn-primary" href="start.html">Start a medical visit{icon('arrow')}</a></div></div>
<div class="panel"><h3 style="margin-bottom:16px">What we treat</h3><ul class="ticks cols2">{''.join(f'<li>{E(t)}</li>' for t in TREATS)}</ul></div>
</div></section>
<section id="family"{alt}><div class="wrap">
{sec_head('Family medicine', 'Care for the whole person.', 'Our practitioners take a whole-person approach to healthcare, with continuing care for school-age children and adults of all genders. You get individual attention, from prevention to everyday illness.')}
{cards([
    ('leaf', 'Preventive care', 'Routine checkups to keep you healthy, not just get you well.'),
    ('chart', 'Health-risk assessments', 'Understand your risks and what to watch for.'),
    ('user', 'Healthy lifestyle counseling', 'Personalized guidance on staying healthy.'),
])}
</div></section>
<section><div class="wrap split">
<div><span class="chip">Mental health</span><h2 style="margin:14px 0 16px">Need someone to talk to?</h2>
<p class="section-text">Life can sometimes feel out of control. If you are seeking therapy, or dealing with anxiety, depression or anger, our sister practice ESE Mental Health can help, from wherever you're most comfortable.</p>
<div class="ctas">{a(L['mh'], 'Visit ESE Mental Health', 'btn btn-primary', 'arrow')}</div></div>
<div class="panel"><h3 style="margin-bottom:14px">What you need for a visit</h3><ul class="ticks"><li>A web camera</li><li>A microphone</li><li>Internet access</li><li>Or just your phone or tablet</li></ul></div>
</div></section>
{cta_band('Ready to schedule your appointment?', 'Fill out our form and we will call you, usually in under 10 minutes.', ('start.html', 'Book a visit'))}
{es_band()}"""
    return page(look, "care.html", "Acute Care & Family Medicine | ESE Telehealth",
                "Telehealth for flu, strep throat, rashes, allergies, minor injuries and more, plus preventive family medicine.", body)


def schools(look):
    alt = ' class="alt"' if look in (2, 7) else (' class="white"' if look == 3 else "")
    dark = ' class="dark"' if look == 3 else alt
    body = page_hero("Telehealth for schools", "Improving accessibility and quality of care, without leaving school.",
                     "Reduce time away from work and school for parents, students and staff with real-time virtual visits with medical professionals.")
    body += f"""<section><div class="wrap split">
<div><span class="chip">A turn-key program</span><h2 style="margin:14px 0 16px">Bridging the gap between K-12 campuses and accessible healthcare.</h2>
<p>ESE Telehealth gives schools a true turn-key platform: we place the hardware and software in your schools and add the resources to run a safe, secure telehealth program.</p>
<p>On-demand access to nurse practitioners eases the administrative load of student healthcare. Students get back to the classroom sooner and stay healthier, which supports learning and the school's funding. Parents get live notifications of visits and spend less time away from work.</p>
<div class="ctas">{a(P['demo'], 'Request a demo', 'btn btn-primary', 'arrow')}<a class="btn btn-ghost" href="faq.html">Read the FAQ</a></div>
<div style="margin-top:24px">{video_tile(L['schoolvideo'], 'Watch how it works in schools')}</div></div>
<div class="panel"><h3 style="margin-bottom:6px">How a school visit works</h3>
<ul class="ticks" style="margin-top:16px">
<li>The school nurse or medical assistant does a brief triage under ESE and school approved protocols.</li>
<li>The nurse contacts the parent or guardian for consent before any visit. Parents can pick up, join the visit, or let it go ahead.</li>
<li>A nurse practitioner examines the student over video, guiding the nurse through the medical devices.</li>
<li>Prescriptions go to the family's local pharmacy. The full case note is in the patient portal 24/7.</li></ul>
<p class="privacy" style="margin-top:18px">{PRIVACY}</p></div>
</div></section>
<section{dark}><div class="wrap">
{sec_head('What schools get', 'Everything you need to run it.')}
{cards(SCHOOL_FEATURES)}
</div></section>
<section><div class="wrap split" style="align-items:start">
<div><span class="chip">Peripherals</span><h2 style="margin:14px 0 16px">Like a doctor's office, over video.</h2><p>Peripherals are medical devices in participating schools. The nurse practitioner guides the school nurse or assistant in using them to examine the student.</p></div>
<ul class="pill-list" style="align-self:center">{''.join(f'<li>{E(p)}</li>' for p in PERIPHERALS)}</ul>
</div></section>
<section class="warm flush"><div class="wrap">
{sec_head('From our partners', 'What schools say.', '', center=look != 7)}
{quotes_html()}
</div></section>
<section{alt if look != 7 else ""}><div class="wrap split" style="align-items:start">
<div>{sec_head('School FAQ', 'Questions from parents and staff.')}</div>
{faq_html(FAQ_SCHOOL, open_first=True)}
</div></section>
{cta_band('$20,000 for student mental telehealth', "Georgia's FY2026 budget (HB 68) gives every public middle and high school $20,000 for student mental telehealth. Our sister practice ESE Mental Health is included on GaDOE's Telehealth Vendor List for Student Mental Health Services and puts licensed therapists a video call away from your students, and your teachers too.", (L['mh'], 'See ESE Mental Health for schools'))}
{cta_band('Want to see a demo?', 'See how ESE Telehealth works in a school nurse\'s office.', (P['demo'], 'Request a demo'), ('start.html', 'Book a visit as a patient'))}"""
    return page(look, "schools.html", "Telehealth for Schools | ESE Telehealth",
                "Turn-key school telehealth for Georgia: equipment, white-glove installation, training, 24/7 tech support and live access to a nurse practitioner.", body, faq=FAQ_SCHOOL)


def business(look):
    alt = ' class="alt"' if look in (2, 7) else (' class="white"' if look == 3 else "")
    body = page_hero("Telehealth for businesses", "Flexible options for your employees.",
                     "ESE Telehealth specializes in benefits for small and mid-sized businesses. Offer employees the benefit of telehealth while reducing absenteeism and turnover.")
    body += f"""<section><div class="wrap split">
<div><span class="chip">Healthcare savings for you</span><h2 style="margin:14px 0 16px">Reduce absenteeism and give better care.</h2>
<p class="section-text">With 24/7 access to board-certified doctors and nurse practitioners, your employees get the care they need any time, anywhere. That means fewer sick days, healthier employees, and savings for you and your team.</p>
<div class="ctas">{a(P['demo'], 'Schedule a demo', 'btn btn-primary', 'arrow')}<a class="btn btn-ghost" href="start.html">Book a visit</a></div></div>
<div class="panel"><h3 style="margin-bottom:14px">Why ESE Telehealth?</h3><ul class="ticks"><li>No insurance claims. No deductibles.</li><li>A custom plan built around your business</li><li>Equipment installed onsite, with tech support</li><li>A nurse to talk to after work hours</li></ul></div>
</div></section>
<section{alt}><div class="wrap">
{sec_head('What you get', 'Built for small and mid-sized businesses.')}
{cards(BIZ_FEATURES)}
</div></section>
{cta_band('Want to schedule a demo?', 'Tell us about your team and we will build a plan that fits.', (P['demo'], 'Schedule a demo'), ('faq.html', 'Read the FAQ'))}"""
    return page(look, "business.html", "Telehealth for Businesses | ESE Telehealth",
                "Telehealth benefits for small and mid-sized Georgia businesses: fewer sick days, no claims or deductibles, custom plans and onsite support.", body)


def start(look):
    body = page_hero("Get started", "How can we help you today?",
                     f"Choose the option that fits. Questions? Call <a href=\"{tel(PHONE)}\" style=\"font-weight:700\">{PHONE}</a>.")
    body += f"""<section><div class="wrap">
<div class="grid g2">
<a class="choice" href="{P['visit']}"><span class="tile">{icon('steth')}</span><h2>I'm feeling sick</h2><p>I'm unwell and have health symptoms.</p><span class="more">Start a medical visit{icon('arrow')}</span></a>
<a class="choice" href="{L['mh']}" target="_blank" rel="noopener"><span class="tile">{icon('chat')}</span><h2>I'd like to talk to someone</h2><p>I'm seeking therapy, or dealing with anxiety, depression or anger. Through ESE Mental Health.</p><span class="more">Go to ESE Mental Health{icon('arrow')}</span></a>
<a class="choice" href="{P['employee']}"><span class="tile">{icon('brief')}</span><h2>I work for Door Controls USA</h2><p>Employee registration for a medical visit.</p><span class="more">Start employee registration{icon('arrow')}</span></a>
<a class="choice" href="{P['otherforms']}"><span class="tile">{icon('file')}</span><h2>Other medical forms</h2><p>Forms our staff asked you to fill out.</p><span class="more">Open other forms{icon('arrow')}</span></a>
</div>
<div class="grid g2" style="margin-top:22px">
<a class="contact-card" href="{L['portal']}" target="_blank" rel="noopener"><span class="tile">{icon('user')}</span><span><small>Already a patient?</small><b>Open the Patient Portal</b></span></a>
<a class="contact-card" href="{P['es_visit']}"><span class="tile">{icon('globe')}</span><span><small>¿Prefiere español?</small><b>Formularios en español</b></span></a>
</div>
</div></section>
<section class="alt flush"><div class="wrap">
{sec_head('What happens next', 'After you send the form.')}
{steps_html()}
</div></section>"""
    return page(look, "start.html", "Get Started | ESE Telehealth", "Start a medical visit, a therapy visit, or fill out other medical forms.", body)


def support(look):
    body = page_hero("Support & pay", "We're here to help, 24/7.",
                     "Our tech support team is standing by 24/7 to make sure your telehealth visit goes smoothly. Contact us with any visit, IT, insurance or billing question.")
    body += f"""<section><div class="wrap">
<div class="grid g2">
<a class="contact-card" href="{tel(PHONE_VISIT)}"><span class="tile">{icon('phone')}</span><span><small>Support, and questions about a visit ({hours_span()})</small><b>{PHONE_VISIT}</b></span></a>
<a class="contact-card" href="{tel(PHONE)}"><span class="tile">{icon('phone')}</span><span><small>General questions</small><b>{PHONE}</b></span></a>
<a class="contact-card" href="mailto:{EMAIL}"><span class="tile">{icon('mail')}</span><span><small>Email us</small><b>{EMAIL}</b></span></a>
<div class="contact-card"><span class="tile">{icon('fax')}</span><span><small>Fax</small><b>{FAX}</b></span></div>
</div>
<div class="ctas">{a(P['supportform'], 'Submit a support request', 'btn btn-primary', 'arrow')}<a class="btn btn-ghost" href="{P['contact']}">All the ways to reach us</a></div>
</div></section>
<section id="pay" class="band-sec flush"><div class="wrap"><div class="band">
<div><h2>Quick Pay</h2><p style="font-size:1.1rem;margin:.6em 0 0">Pay your ESE Telehealth bill online in a couple of minutes. Questions about the form? Call {PHONE}.</p></div>
<div class="ctas" style="margin-top:0">{a(P['quickpay'], 'Pay a bill', 'btn btn-primary', 'arrow')}</div>
</div></div></section>
<section class="flush"><div class="wrap split" style="align-items:start">
<div>{sec_head('Billing', 'How payment works.')}</div>
{faq_html(SUPPORT_FAQ, open_first=True)}
</div></section>
{es_band()}"""
    return page(look, "support.html", "Support & Quick Pay | ESE Telehealth", "24/7 support by phone or email, and pay a bill online with Quick Pay.", body, faq=SUPPORT_FAQ)


# General questions from today's esetelehealth.com that the patient FAQ doesn't already answer.
# "Is the video visit recorded?" and "Can the provider prescribe medication?" are answered by the
# staff FAQ.
FAQ_GENERAL_KEEP = [qa for qa in FAQ_GENERAL if not qa[0].startswith(("Is the video visit recorded", "Can the provider prescribe"))]


def faq_fill(text, lang="en"):
    t = lambda en, sp: sp if lang == "es" else en
    call = t("call us at", "llámenos al") + f' <a href="{tel(PHONE_VISIT)}">{PHONE_VISIT}</a>'
    crisis = t("call or text", "llame o envíe un mensaje de texto al") + ' <a href="tel:988">988</a>'
    out = (text.replace("{START}", t('<a href="start.html">Go to Book a visit</a>', '<a href="es/start/index.html">Vaya a Reservar una consulta</a>'))
               .replace("{PRICES}", t('Our self-pay rates are on <a href="index.html#prices">our home page</a>',
                                      'Nuestras tarifas de pago directo están en <a href="es/index.html#precios">nuestra página de inicio</a>'))
               .replace("{PAY}", a(lp(lang, P["quickpay"]), "Quick Pay"))
               .replace("{CRISIS_ANSWER}", CRISIS_BOX[lang])
               .replace("{HOURS}", hours_span(lang)))
    # {CALL} and {CRISIS} open a sentence ("{CALL} and ...") or sit inside one ("please {CALL} to ...")
    for token, words in (("CALL", call), ("CRISIS", crisis)):
        out = re.sub(r"(^|[.!?] )\{%s\}" % token, lambda m: m.group(1) + words[0].upper() + words[1:], out)
        out = out.replace("{%s}" % token, words)
    return out


def plain(text, lang="en"):
    return html.unescape(re.sub(r"<[^>]+>", "", faq_fill(text, lang)))


def check_twins():
    """The Spanish patient FAQ has the same topics and as many questions and links as the English one."""
    for en, sp in zip(PATIENT_FAQ, PATIENT_FAQ_ES, strict=True):
        same = en["id"] == sp["id"] and len(en["items"]) == len(sp["items"]) and ("intro" in en) == ("intro" in sp)
        tokens = [n for n, ((_, x), (_, y)) in enumerate(zip(en["items"], sp["items"]), 1)
                  if sorted(re.findall(r"\{\w+\}", x)) != sorted(re.findall(r"\{\w+\}", y))]
        if not same or tokens:
            raise SystemExit(f"patient_faq_es.py doesn't match patient_faq.py: topic {en['id']}, questions {tokens or 'missing or extra'}")


def staff_note(key):
    if not STAGING or key not in STAFF_NOTES:
        return ""
    return f'<p class="staff-note"><b>Staff note:</b> {E(STAFF_NOTES[key])}</p>'


def faq_rich(items, lang="en"):
    """Like faq_html, but answers may carry links (our own strings from patient_faq.py)."""
    out = []
    for q, ans in items:
        text = faq_fill(ans, lang)
        out.append(f'<details><summary>{E(q)}</summary><p{"" if "<" in text else ed(faq_key(q), "FAQ answer: " + q, "long")}>{text}</p></details>')
    return '<div class="faq">' + "".join(out) + "</div>"


def faq(look, lang="en"):
    """FAQ page, English and Spanish: crisis box, search, the 14 patient topics, then general and school questions."""
    es = lang == "es"
    t = lambda en, sp: sp if es else en
    note = (lambda key: "") if es else staff_note      # staff notes are on the English page only
    patient, general, school = (PATIENT_FAQ_ES, FAQ_GENERAL_ES, FAQ_SCHOOL_ES) if es else (PATIENT_FAQ, FAQ_GENERAL_KEEP, FAQ_SCHOOL)
    alt = ' class="alt"' if look in (2, 7) else (' class="white"' if look == 3 else "")
    phone = f'<a href="{tel(PHONE_VISIT)}" style="font-weight:700">{PHONE_VISIT}</a>'
    mail = f'<a href="mailto:{EMAIL}" style="font-weight:700">{EMAIL}</a>'
    body = page_hero(t("Frequently asked questions", "Preguntas frecuentes"), t("Questions? We have answers.", "¿Preguntas? Tenemos respuestas."),
                     t(f"Can't find yours? Call {phone} ({hours_span()}) or email {mail}.", f"¿No encuentra la suya? Llame al {phone} ({hours_span('es')}) o escriba a {mail}."))
    about, sick = t("About ESE Telehealth", "Acerca de ESE Telehealth"), t("Sick visits at school", "Consultas en la escuela")
    back = f'<a class="faq-back" href="#faqSearch">{t("Back to topics", "Volver a los temas")}</a>'
    topics = [(s_["id"], s_["title"]) for s_ in patient] + [("about", about), ("school", sick)]
    body += f"""<section class="faq-top"><div class="wrap">
<div class="crisis-box" role="note" aria-label="{t('Crisis help', 'Ayuda en una crisis')}">{CRISIS_BOX[lang]}</div>
{note('page')}{note('unanswered')}
<div class="faq-tools"><label for="faqSearch">{t('Search the questions', 'Buscar en las preguntas')}</label><input id="faqSearch" type="search" placeholder="{t('Try refill, copay, ADHD, school excuse', 'Pruebe resurtido, copago, TDAH, justificante')}" autocomplete="off"><p id="faqCount" class="faq-count" aria-live="polite"></p></div>
<nav class="faq-topics" aria-label="{t('Question topics', 'Temas de las preguntas')}"><ul>{''.join(f'<li><a href="#{i}">{E(name)}</a></li>' for i, name in topics)}</ul></nav>
</div></section>"""
    for n, sec in enumerate(patient):
        cls = alt.replace('class="', 'class="faq-sec ') if (n % 2 and alt) else ' class="faq-sec"'
        intro = f'<p class="faq-intro">{faq_fill(sec["intro"], lang)}</p>' if sec.get("intro") else ""
        body += f"""<section{cls} id="{sec['id']}"{help_attrs(sec['id'], sec['title'], lang)}><div class="wrap split" style="align-items:start">
<div><h2 class="faq-h">{E(sec['title'])}</h2>{intro}{note(sec['id'])}{back}</div>
{faq_rich(sec['items'], lang)}
</div></section>"""
    body += f"""<section id="about" class="faq-sec"{help_attrs('about', about, lang)}><div class="wrap split" style="align-items:start">
<div><h2 class="faq-h">{about}</h2>{back}</div>
{faq_html(general)}
</div></section>
<section{alt.replace('class="', 'class="faq-sec ') if alt else ' class="faq-sec"'} id="school"{help_attrs('school', sick, lang)}><div class="wrap split" style="align-items:start">
<div><h2 class="faq-h">{sick}</h2><p class="faq-intro">{t('For parents and school staff at schools with an ESE Telehealth room.', 'Para padres y personal de escuelas con un salón de ESE Telehealth.')}</p><a class="btn btn-ghost" href="{t('schools.html', 'es/schools/index.html')}">{t('Telehealth for schools', 'Telesalud para escuelas')}</a></div>
{faq_html(school)}
</div></section>
<p id="faqNone" class="wrap faq-none" hidden>{t('No questions match. Try another word, or call', 'Ninguna pregunta coincide. Pruebe otra palabra o llame al')} <a href="{tel(PHONE_VISIT)}">{PHONE_VISIT}</a>.</p>
{cta_band(t('Ready to schedule your appointment?', '¿Listo para programar su cita?'), t('Fill out our form and we will call you, usually in under 10 minutes.', 'Llene nuestro formulario y lo llamaremos, por lo general en menos de 10 minutos.'), (t('start.html', 'es/start/index.html'), t('Book a visit', 'Reservar una consulta')))}
<script>
(function () {{
  var box = document.getElementById("faqSearch"), count = document.getElementById("faqCount"), none = document.getElementById("faqNone");
  var secs = [].slice.call(document.querySelectorAll(".faq-sec"));
  // Accents don't matter: "telefono" finds "teléfono"
  function flat(s) {{ return s.toLowerCase().normalize("NFD").replace(/[\\u0300-\\u036f]/g, ""); }}
  box.addEventListener("input", function () {{
    var q = flat(box.value.trim()), shown = 0;
    secs.forEach(function (sec) {{
      var any = false;
      [].forEach.call(sec.querySelectorAll("details"), function (d) {{
        var hit = !q || flat(d.textContent).indexOf(q) > -1;
        d.hidden = !hit; d.open = !!q && hit;
        if (hit) {{ any = true; shown++; }}
      }});
      sec.hidden = !any;
    }});
    none.hidden = shown > 0;
    count.textContent = q ? shown + (shown === 1 ? "{t(' question matches', ' pregunta coincide')}" : "{t(' questions match', ' preguntas coinciden')}") : "";
  }});
}})();
</script>"""
    items = [(q, plain(ans, lang)) for sec in patient for q, ans in sec["items"]] + general + school
    if es:
        return page(look, "es/faq/index.html", "Preguntas frecuentes | ESE Telehealth",
                    "Respuestas a las preguntas de los pacientes: pacientes nuevos, seguro y facturación, citas, telesalud, evaluaciones, medicamentos, resurtidos, terapia, niños y escuela, expedientes, privacidad y ayuda en una crisis.", body, lang="es", faq=items)
    return page(look, "faq.html", "FAQ | ESE Telehealth", "Answers to patients' questions: new patients, insurance and billing, appointments, telehealth, evaluations, medication, refills, therapy, children and school, records, privacy and crisis help.", body, faq=items)


def home_es(look):
    """Spanish home: one page with how it works, services, prices, where to start, payment and FAQ."""
    art = hero_illustration().replace('aria-label="A school with a video visit window showing a nurse practitioner"',
                                      'aria-label="Una escuela con una ventana de consulta por video con una enfermera practicante"')
    art = art.replace(">Call back</text>", ">Le llamamos</text>").replace(">under 10 min</text>", ">en menos de 10 min</text>")
    for a_, b_ in LOOKS[look].get("svg", {}).items():
        art = art.replace(a_, b_)
    badges = (f'<div class="badges"><span>{icon("shield")}Cumple 100% con HIPAA</span><span>{icon("clock")}Consultas por enfermedad en unas 2 horas</span><span>{icon("card")}Seguro o tarifa fija</span></div>'
              f'<p class="privacy">{PRIVACY_ES}</p>')
    steps = '<div class="grid g4 steps">' + "".join(
        f'<div class="step"><div class="n">{i}</div><h3>{E(t)}</h3><p>{E(d)}</p></div>' for i, (t, d) in enumerate(STEPS_ES, 1)) + "</div>"
    services = '<div class="grid g3">' + "".join(
        f'<div class="card"><span class="tile">{icon(ico)}</span><h3>{E(t)}</h3><p>{E(d)}</p>'
        + (a(L["mh_es"], "Visitar ESE Mental Health", "more", "arrow") if ico == "chat" else "") + "</div>"
        for ico, t, d in SERVICES_ES) + "</div>"
    prices = '<div class="grid g3 prices">' + "".join(
        f'<div class="price{" hl" if i == 0 else ""}"><b>{E(n)}</b><h3>{E(t)}</h3><p>{E(d)}</p></div>' for i, (n, t, d) in enumerate(PRICES_ES)) + "</div>"
    dark = " dark" if look == 3 else ""
    alt = ' class="alt"' if look in (2, 7) else (' class="white"' if look == 3 else "")
    if LOOKS[look]["hero"] == "blend":
        top = blend_hero(TAGLINE_ES, "Siéntase mejor, más rápido, desde cualquier lugar.",
                         "Vea por video a una enfermera practicante certificada desde su teléfono, tableta o computadora. $65 la primera consulta, $45 después, o el copago de su seguro.",
                         f'{a(P["es_visit"], "Completar formularios en español", "btn btn-primary")}<a class="btn btn-ghost" href="#precios">Ver precios</a>',
                         ["Cumple 100% con HIPAA", "Consultas por enfermedad en unas 2 horas", "Seguro o tarifa fija"], "Un estudiante en una consulta por video en una computadora portátil")
    else:
        top = f"""<section class="hero"><div class="wrap split">
<div><span class="chip">Atención médica virtual en Georgia</span><h1>Siéntase mejor, más rápido, <span class="u">desde cualquier lugar.</span></h1>
<p class="lead">Evite el viaje al consultorio. Vea por video a una enfermera practicante certificada desde su teléfono, tableta o computadora, para enfermedades comunes, chequeos y más.</p>
<div class="ctas">{a(P['es_visit'], 'Completar formularios en español', 'btn btn-primary', 'arrow')}<a class="btn btn-ghost" href="#precios">Ver precios</a></div>{badges}</div>
<div class="hero-art">{art}</div>
</div></section>
"""
    body = top + f"""<section id="como"><div class="wrap">{'<div class="panel">' if fam(look) == 1 else ""}
{sec_head('Cómo funciona', 'Empezar es sencillo.', 'Atención médica de calidad en cuatro pasos.')}
{steps}
<div class="ctas" style="margin-top:36px">{a(P['es_visit'], 'Programar su consulta', 'btn btn-primary', 'arrow')}</div>
{'</div>' if fam(look) == 1 else ''}</div></section>
<section id="precios" class="pricing{dark}"><div class="wrap">
{sec_head('Precios', 'Precios sencillos y honestos.', 'Dos formas de pagar. Elija la que más le convenga.')}
{prices}
<div class="plans"><h3>Planes de seguro que aceptamos</h3><p{ed("insurance-plans", "Insurance plans we take (ESE Telehealth list)", "long")}>Trabajamos con la mayoría de los planes de seguro principales. Llame al {PHONE_VISIT} y verificaremos si estamos dentro de la red de su plan.</p>
<p>¿Necesita ayuda con un copago? ESE tiene un programa de ayuda con los copagos. Pregunte a nuestro equipo cuando llame.</p></div>
</div></section>
<section id="servicios"{alt}><div class="wrap">
{sec_head('Nuestros servicios', 'Atención para la vida diaria.', 'Desde problemas médicos generales y atención inmediata hasta salud mental y terapia, nuestro equipo certificado lo ayuda desde donde se sienta más cómodo.')}
{services}
<div class="panel" style="margin-top:28px"><h3 style="margin-bottom:16px">Algunas de las cosas que tratamos</h3><ul class="ticks cols2">{''.join(f'<li>{E(t)}</li>' for t in TREATS_ES)}</ul></div>
</div></section>
<section id="empezar"><div class="wrap">
{sec_head('Comenzar', '¿Cómo podemos ayudarle hoy?', f'Elija la opción que le corresponda. ¿Preguntas? Llame al <a href="{tel(PHONE)}" style="font-weight:700">{PHONE}</a>.')}
<div class="grid g2">
<a class="choice" href="{P['es_visit']}"><span class="tile">{icon('steth')}</span><h3>Me siento enfermo</h3><p>Me siento mal y tengo síntomas. Complete los formularios en español y nuestro equipo lo llamará.</p><span class="more">Completar formularios en español{icon('arrow')}</span></a>
<a class="choice" href="{L['mh_es']}" target="_blank" rel="noopener"><span class="tile">{icon('chat')}</span><h3>Quiero hablar con alguien</h3><p>Busco terapia o tengo ansiedad, depresión o enojo. A través de ESE Mental Health.</p><span class="more">Ir a ESE Mental Health en español{icon('arrow')}</span></a>
<a class="choice" href="es/{P['employee']}"><span class="tile">{icon('brief')}</span><h3>Trabajo para Door Controls USA</h3><p>Registro de empleados para una consulta médica. El formulario está en inglés.</p><span class="more">Abrir el registro de empleados{icon('arrow')}</span></a>
<a class="choice" href="es/{P['otherforms']}"><span class="tile">{icon('file')}</span><h3>Otros formularios médicos</h3><p>Formularios que nuestro personal le pidió llenar. Están en inglés; llámenos si necesita ayuda.</p><span class="more">Abrir otros formularios{icon('arrow')}</span></a>
</div></div></section>
<section id="pagar" class="band-sec flush"><div class="wrap"><div class="band">
<div><h2>Ayuda y pagos</h2><p style="font-size:1.1rem;margin:.6em 0 0">¿Preguntas sobre una consulta, su seguro o una factura? Llame al <a href="{tel(PHONE_VISIT)}" style="color:#fff;font-weight:700">{PHONE_VISIT}</a> ({hours_span("es")}) o escriba a <a href="mailto:{EMAIL}" style="color:#fff;font-weight:700">{EMAIL}</a>. Pague su factura en línea con Quick Pay.</p>{f'<p>{PRIVACY_ES}</p>' if look == 7 else ''}</div>
<div class="ctas" style="margin-top:0">{a('es/' + P['quickpay'], 'Pagar una factura', 'btn btn-primary', 'arrow')}{a(L['portal'], 'Portal del paciente', 'btn btn-ghost')}</div>
</div></div></section>
<section id="preguntas"{alt if look != 7 else ""}><div class="wrap split" style="align-items:start">
<div>{sec_head('Preguntas', 'Preguntas frecuentes.', 'Respuestas rápidas para pacientes y padres.')}</div>
{faq_html(FAQ_ES, open_first=True)}
</div></section>"""
    return page(look, "es/index.html", "ESE Telehealth en español | Telesalud sencilla y económica en Georgia",
                "Vea por video a una enfermera practicante certificada desde cualquier dispositivo. $65 la primera consulta, $45 después, o su copago. Formularios en español.", body, lang="es", faq=FAQ_ES)


# ---------------------------------------------------------------- inner pages (Dec 21 2026: parity with ese-dashboard PR #245)
def jotform_slot(key, lang="en"):
    """Dashed box where John's styled HIPAA JotForm goes, with phone and email so the page works today.
    The HTML comment says exactly what to paste. Live IDs are a reference only; no form answers live here."""
    f = FORMS[key]
    es = lang == "es"
    title = f[lang][0]
    ref = f.get("ref") or ""
    live = f.get("live_es") if (es and f.get("live_es")) else f.get("live")
    ref_line = f"Live form ID for reference only: {live}" if live else f"Reference: {ref}"
    if es and not f.get("live_es") and f.get("live"):
        ref_line += " (the live form is in English; a Spanish version would be new)"
    q = "?language=es" if es else ""
    comment = f"""<!--
  JOTFORM PLACEHOLDER: {title} ({'Spanish' if es else 'English'})
  {ref_line}
  John's styled HIPAA form is not pasted in yet.
  When it is ready:
    1. Replace PASTE_FORM_ID with the styled form ID
    2. Uncomment the iframe and the two script tags
    3. Remove this placeholder box (the div class="jotform-slot")
  Auto-resize embed host: https://hipaa.jotform.com/
  Suggested iframe + script:
  <iframe id="JotFormIFrame-PASTE_FORM_ID" title="{title}"
    src="https://hipaa.jotform.com/PASTE_FORM_ID{q}"
    style="width:100%;min-height:720px;border:0"
    allow="geolocation; microphone; camera; fullscreen"></iframe>
  <script src="https://hipaa.jotform.com/s/umd/latest/for-form-embed-handler.js"></script>
  <script>window.jotformEmbedHandler("iframe[id='JotFormIFrame-PASTE_FORM_ID']", "https://hipaa.jotform.com/")</script>
-->"""
    phones = (f'<a href="{tel(PHONE_VISIT)}"{ed("phone-visit", "Visit and billing questions phone", "phone")}>{PHONE_VISIT}</a>',
              f'<a href="{tel(PHONE)}"{ed("phone-main", "Main phone (top bar and footer)", "phone")}>{PHONE}</a>',
              f'<a href="mailto:{EMAIL}"{ed("email", "Contact email", "email")}>{EMAIL}</a>')
    if es:
        english = ('<p>El formulario actual está en inglés. Si necesita ayuda en español, llámenos y lo llenamos con usted.</p>'
                   if not f.get("live_es") else "")
        box = f"""<div class="jotform-slot" data-jotform-slot="{E(title)}">
<p class="jotform-kicker">Espacio para el formulario</p>
<h2>El formulario en línea aparecerá aquí</h2>
<p>{f['es'][2]}</p>{english}
<p>Este espacio está listo para nuestro formulario seguro en línea. Mientras tanto, llámenos o escríbanos y le ayudamos de inmediato.</p>
<p class="jotform-fallback">Llame al {phones[0]} · Línea principal {phones[1]} · Correo {phones[2]}</p>
<p class="jotform-hours">Horario de oficina: {hours_span("es")}</p>
<p class="privacy">{PRIVACY_ES}</p>
</div>"""
    else:
        box = f"""<div class="jotform-slot" data-jotform-slot="{E(title)}">
<p class="jotform-kicker">Form placeholder</p>
<h2>The online form will appear here</h2>
<p>{f['en'][2]}</p>
<p>This slot is ready for our secure online form. Until then, call or email us and we will help you right away.</p>
<p class="jotform-fallback">Call {phones[0]} · Main line {phones[1]} · Email {phones[2]}</p>
<p class="jotform-hours">Office hours: {hours_span()}</p>
<p class="privacy">{PRIVACY}</p>
</div>"""
    return comment + "\n" + box


def lp(lang, key):
    """A page key in the given language (Spanish pages live under es/)."""
    return ("es/" + key) if lang == "es" and not key.startswith("es/") else key


def form_page(look, key, lang="en"):
    es = lang == "es"
    title, h1, lead = FORMS[key][lang]
    hub = lp(lang, P["forms"])
    chip = "Formularios" if es else "Forms"
    extra = ""
    if key == "visit":
        extra = f"""<section class="alt flush"><div class="wrap">
{sec_head('Qué sigue' if es else 'What happens next', 'Después de enviar el formulario.' if es else 'After you send the form.')}
{steps_es_html() if es else steps_html()}
</div></section>"""
    if key == "quickpay":
        extra = f"""<section class="flush"><div class="wrap"><p>{'¿Preguntas sobre una factura? Llame al' if es else 'Questions about a bill? Call'} <a href="{tel(PHONE_VISIT)}">{PHONE_VISIT}</a>.</p></div></section>"""
    back = f'<p class="back-link"><a href="{hub}">{"Ver todos los formularios" if es else "See all forms"}</a></p>'
    body = page_hero(chip, E(h1), E(lead)) + f"""<section class="page-body"><div class="wrap">
{back}
{jotform_slot(key, lang)}
</div></section>{extra}"""
    cur = lp(lang, P[key])
    return page(look, cur, f"{title} | ESE Telehealth", lead, body, lang=lang)


def forms_hub(look, lang="en"):
    es = lang == "es"
    def card(ico, h, p, href, more):
        return f'<a class="choice" href="{href}"{" target=\"_blank\" rel=\"noopener\"" if ext(href) else ""}><span class="tile">{icon(ico)}</span><h2>{E(h)}</h2><p>{E(p)}</p><span class="more">{E(more)}{icon("arrow")}</span></a>'
    if es:
        cards_ = [card("steth", "Consulta médica", "Me siento mal y tengo síntomas. Registro en español.", lp(lang, P["visit"]), "Empezar una consulta"),
                  card("brief", "Empleados de Door Controls USA", "Registro de empleados para una consulta médica.", lp(lang, P["employee"]), "Registro de empleados"),
                  card("file", "Otros formularios médicos", "Formularios que nuestro personal le pidió llenar.", lp(lang, P["otherforms"]), "Abrir otros formularios"),
                  card("phone", "Solicitud de ayuda", "Preguntas sobre una consulta, la tecnología, el seguro o una factura.", lp(lang, P["supportform"]), "Pedir ayuda"),
                  card("card", "Pagar una factura (Quick Pay)", "Pague su factura de ESE Telehealth en línea.", lp(lang, P["quickpay"]), "Pagar una factura"),
                  card("school", "Escuelas y empresas", "Solicite una demostración o una reunión.", lp(lang, P["demo"]), "Solicitar una demostración"),
                  card("chat", "Terapia", "Para terapia, ansiedad, depresión o enojo, visite nuestra práctica hermana ESE Mental Health.", L["mh_es"], "Ir a ESE Mental Health"),
                  card("user", "Portal del paciente", "¿Ya es paciente? Vea sus notas de consulta y su información.", L["portal"], "Abrir el portal")]
        body = page_hero("Formularios", "Todos nuestros formularios en un solo lugar.", "Elija el formulario que necesita. ¿No sabe cuál? Llame al " + f'<a href="{tel(PHONE_VISIT)}" style="font-weight:700">{PHONE_VISIT}</a>.')
        title, desc = "Formularios | ESE Telehealth", "Formularios de ESE Telehealth: consulta médica, empleados, otros formularios médicos, ayuda, pagos y demostraciones."
    else:
        cards_ = [card("steth", "Medical visit", "I'm unwell and have health symptoms. New and returning patients.", P["visit"], "Start a medical visit"),
                  card("brief", "Door Controls USA employees", "Employee registration for a medical visit.", P["employee"], "Start employee registration"),
                  card("file", "Other medical forms", "Forms our staff asked you to fill out.", P["otherforms"], "Open other forms"),
                  card("phone", "Support request", "Questions about a visit, your technology, insurance or a bill.", P["supportform"], "Ask for help"),
                  card("card", "Quick Pay", "Pay your ESE Telehealth bill online.", P["quickpay"], "Pay a bill"),
                  card("school", "Schools and businesses", "Request a demo or a meeting.", P["demo"], "Request a demo"),
                  card("chat", "Therapy", "For therapy, anxiety, depression or anger, see our sister practice ESE Mental Health.", L["mh"], "Go to ESE Mental Health"),
                  card("user", "Patient Portal", "Already a patient? See your visit notes and information.", L["portal"], "Open the portal")]
        body = page_hero("Forms", "All of our forms in one place.", "Pick the form you need. Not sure which one? Call " + f'<a href="{tel(PHONE_VISIT)}" style="font-weight:700">{PHONE_VISIT}</a>.')
        title, desc = "Forms | ESE Telehealth", "ESE Telehealth forms: medical visit registration, employee registration, other medical forms, support requests, Quick Pay and demo requests."
    body += f"""<section><div class="wrap"><div class="grid g2">{''.join(cards_)}</div></div></section>
{cta_band('¿Prefiere hablar con alguien?' if es else 'Rather talk to someone?', (f'Llame al {PHONE_VISIT} ({HOURS_ES}) y lo ayudamos a llenar cualquier formulario.' if es else f'Call {PHONE_VISIT} ({HOURS}) and we will help you with any form.'), (lp(lang, P['contact']), 'Contacto' if es else 'Contact us'))}"""
    return page(look, lp(lang, P["forms"]), title, desc, body, lang=lang)


def contact_page(look, lang="en"):
    es = lang == "es"
    t = (lambda e_, s_: s_ if es else e_)
    body = page_hero(t("Contact us", "Contacto"), t("We're here to help.", "Estamos para ayudarle."),
                     t("Call, email or send a message. We answer questions about visits, technology, insurance and billing.",
                       "Llame, escriba o envíe un mensaje. Respondemos preguntas sobre consultas, tecnología, seguros y facturas."))
    body += f"""<section><div class="wrap">
<div class="grid g2">
<a class="contact-card" href="{tel(PHONE_VISIT)}"><span class="tile">{icon('phone')}</span><span><small>{t('Support, and questions about a visit', 'Ayuda y preguntas sobre una consulta')} ({hours_span(lang)})</small><b{ed("phone-visit", "Visit and billing questions phone", "phone")}>{PHONE_VISIT}</b></span></a>
<a class="contact-card" href="{tel(PHONE)}"><span class="tile">{icon('phone')}</span><span><small>{t('General questions', 'Preguntas generales')}</small><b{ed("phone-main", "Main phone (top bar and footer)", "phone")}>{PHONE}</b></span></a>
<a class="contact-card" href="mailto:{EMAIL}"><span class="tile">{icon('mail')}</span><span><small>{t('Email us', 'Escríbanos')}</small><b{ed("email", "Contact email", "email")}>{EMAIL}</b></span></a>
<div class="contact-card"><span class="tile">{icon('fax')}</span><span><small>Fax</small><b>{FAX}</b></span></div>
</div>
<div class="grid g2" style="margin-top:22px">
<div class="panel"><h2 style="margin:0 0 12px;font-size:1.3rem">{t('Visit or write', 'Visítenos o escríbanos')}</h2><address style="font-style:normal">{t('Office', 'Oficina')}: {OFFICE[0]}, {OFFICE[1]}, {OFFICE[2]} {OFFICE[3]}<br>{t('Mail', 'Correo postal')}: {MAIL[0]}, {MAIL[1]}, {MAIL[2]} {MAIL[3]}</address><p style="margin:12px 0 0">{t('Office hours', 'Horario de oficina')}: {hours_span(lang)}</p></div>
<div class="panel"><h2 style="margin:0 0 12px;font-size:1.3rem">{t('Looking for something else?', '¿Busca otra cosa?')}</h2><ul class="ticks">
<li><a href="{lp(lang, P['supportform'])}">{t('Support request form', 'Formulario de ayuda')}</a></li>
<li><a href="{lp(lang, P['quickpay'])}">{t('Pay a bill (Quick Pay)', 'Pagar una factura (Quick Pay)')}</a></li>
<li><a href="{lp(lang, P['demo'])}">{t('Schools and businesses: request a demo', 'Escuelas y empresas: solicitar una demostración')}</a></li>
<li>{a(L['portal'], t('Patient Portal', 'Portal del paciente'))}</li></ul></div>
</div></div></section>
<section class="page-body alt flush"><div class="wrap">
{jotform_slot('contact', lang)}
</div></section>"""
    return page(look, lp(lang, P["contact"]), t("Contact us | ESE Telehealth", "Contacto | ESE Telehealth"),
                t("Phone, email, fax, addresses and office hours for ESE Telehealth in Ray City, Georgia.",
                  "Teléfono, correo, fax, direcciones y horario de ESE Telehealth en Ray City, Georgia."), body, lang=lang)


def demo_page(look, lang="en"):
    es = lang == "es"
    t = (lambda e_, s_: s_ if es else e_)
    title, h1, lead = FORMS["demo"][lang]
    body = page_hero(t("Schools & businesses", "Escuelas y empresas"), E(h1), E(lead))
    body += f"""<section><div class="wrap split" style="align-items:start">
<div class="panel"><h2 style="margin:0 0 12px;font-size:1.3rem">{t('For schools', 'Para escuelas')}</h2><ul class="ticks">
<li>{t('Equipment, installation and staff training', 'Equipo, instalación y capacitación del personal')}</li>
<li>{t('Live video access to a nurse practitioner', 'Acceso en vivo por video a una enfermera practicante')}</li>
<li>{t('24/7 tech support after delivery', 'Soporte técnico las 24 horas después de la entrega')}</li></ul>
<p style="margin:14px 0 0"><a href="{lp(lang, 'schools.html') if not es else 'es/schools/index.html'}">{t('Telehealth for schools', 'Telesalud para escuelas')}</a></p></div>
<div class="panel"><h2 style="margin:0 0 12px;font-size:1.3rem">{t('For businesses', 'Para empresas')}</h2><ul class="ticks">
<li>{t('A custom plan built around your business', 'Un plan a la medida de su empresa')}</li>
<li>{t('No insurance claims. No deductibles.', 'Sin reclamos de seguro. Sin deducibles.')}</li>
<li>{t('Equipment installed onsite, with tech support', 'Equipo instalado en su sitio, con soporte técnico')}</li></ul>
<p style="margin:14px 0 0"><a href="{'business.html' if not es else 'es/business/index.html'}">{t('Telehealth for businesses', 'Telesalud para empresas')}</a></p></div>
</div></section>
<section class="page-body alt flush"><div class="wrap">
{jotform_slot('demo', lang)}
</div></section>"""
    return page(look, lp(lang, P["demo"]), f"{title} | ESE Telehealth", lead, body, lang=lang)


def about_page(look, lang="en"):
    es = lang == "es"
    t = (lambda e_, s_: s_ if es else e_)
    body = page_hero(t("About us", "Quiénes somos"), t("Simple, affordable, accessible telehealth in Georgia.", "Telesalud sencilla, económica y accesible en Georgia."),
                     t("ESE Telehealth is the medical practice of ESE, based in Ray City, Georgia. We bring a nurse practitioner to you by video, at home, at school or at work.",
                       "ESE Telehealth es la práctica médica de ESE, con sede en Ray City, Georgia. Le acercamos una enfermera practicante por video, en casa, en la escuela o en el trabajo."))
    who = [("user", t("Patients and families", "Pacientes y familias"), t("See a board-certified nurse practitioner by video from your phone, tablet or computer, anywhere in Georgia.", "Vea por video a una enfermera practicante certificada desde su teléfono, tableta o computadora, en cualquier lugar de Georgia."), "care.html" if not es else "es/care/index.html"),
           ("school", t("K-12 schools", "Escuelas de kínder a 12.º grado"), t("A turn-key school telehealth program: equipment, installation, training and 24/7 tech support.", "Un programa completo de telesalud escolar: equipo, instalación, capacitación y soporte técnico las 24 horas."), "schools.html" if not es else "es/schools/index.html"),
           ("brief", t("Small and mid-sized businesses", "Pequeñas y medianas empresas"), t("A telehealth benefit built around your business, with fewer sick days for your team.", "Un beneficio de telesalud a la medida de su empresa, con menos días de enfermedad para su equipo."), "business.html" if not es else "es/business/index.html")]
    cards_ = '<div class="grid g3">' + "".join(
        f'<a class="choice" href="{h}"><span class="tile">{icon(i)}</span><h3>{E(n)}</h3><p>{E(d)}</p><span class="more">{t("Learn more", "Más información")}{icon("arrow")}</span></a>' for i, n, d, h in who) + "</div>"
    quotes = "" if es else f"""<section class="warm flush"><div class="wrap">
{sec_head('From our partners', 'What schools say.', '', center=look != 7)}
{quotes_html()}
</div></section>"""
    body += f"""<section><div class="wrap split" style="align-items:start">
<div><span class="chip">{t('Our care team', 'Nuestro equipo')}</span><h2 style="margin:14px 0 16px">{t('Real clinicians, one video call away.', 'Profesionales reales, a una videollamada de distancia.')}</h2>
<p>{t('Visits are with board-certified nurse practitioners, supervised by physicians and governed by state medical board approved protocols. When a situation requires it, one of our medical doctors can be available.', 'Las consultas son con enfermeras practicantes certificadas, supervisadas por médicos y regidas por protocolos aprobados por la junta médica del estado. Cuando la situación lo requiere, uno de nuestros médicos puede estar disponible.')}</p>
<p>{t('After you send our form, our team usually calls you back in under 10 minutes, and most sick visits are within about 2 hours. Most therapy and medication appointments can be scheduled within 24 to 48 hours. Prescriptions go to the local pharmacy you choose.', 'Después de enviar nuestro formulario, por lo general nuestro equipo lo llama en menos de 10 minutos, y la mayoría de las consultas por enfermedad son en unas 2 horas. La mayoría de las citas de terapia y de medicamentos se pueden programar en un plazo de 24 a 48 horas. Las recetas se envían a la farmacia local que usted elija.')}</p></div>
<div class="panel"><h3 style="margin-bottom:14px">{t('Your privacy', 'Su privacidad')}</h3><p style="margin:0 0 10px">{t('Our platform is 100% HIPAA compliant.', 'Nuestra plataforma cumple 100% con HIPAA.')}</p><p class="privacy" style="margin:0">{PRIVACY_ES if es else PRIVACY}</p></div>
</div></section>
<section class="alt"><div class="wrap">
{sec_head(t('Who we serve', 'A quién atendemos'), t('Care for every part of Georgia life.', 'Atención para cada parte de la vida en Georgia.'))}
{cards_}
</div></section>
{quotes}
<section class="flush"><div class="wrap split">
<div><span class="chip">{t('Our sister practice', 'Nuestra práctica hermana')}</span><h2 style="margin:14px 0 16px">ESE Mental Health</h2>
<p>{t('For therapy and counseling, ESE Mental Health puts licensed therapists a video call away from students, families, teachers and other adults.', 'Para terapia y consejería, ESE Mental Health pone a terapeutas con licencia a una videollamada de distancia de estudiantes, familias, maestros y otros adultos.')}</p>
<div class="ctas">{a(L['mh_es'] if es else L['mh'], t('Visit ESE Mental Health', 'Visitar ESE Mental Health'), 'btn btn-ghost', 'arrow')}</div></div>
<div class="panel"><h3 style="margin-bottom:14px">{t('In English and Spanish', 'En inglés y en español')}</h3><p style="margin:0">{t('Our forms and this website are available in Spanish.', 'Nuestros formularios y este sitio web están disponibles en español.')}</p></div>
</div></section>
{cta_band(t('Ready to feel better?', '¿Listo para sentirse mejor?'), t('Fill out our form and we will call you, usually in under 10 minutes.', 'Llene nuestro formulario y lo llamaremos, por lo general en menos de 10 minutos.'), (lp(lang, P['visit']), t('Book a visit', 'Reservar una consulta')), (lp(lang, P['contact']), t('Contact us', 'Contacto')))}"""
    return page(look, lp(lang, P["about"]), t("About us | ESE Telehealth", "Quiénes somos | ESE Telehealth"),
                t("ESE Telehealth is the medical practice of ESE in Ray City, Georgia: video visits with board-certified nurse practitioners for families, schools and businesses.",
                  "ESE Telehealth es la práctica médica de ESE en Ray City, Georgia: consultas por video con enfermeras practicantes certificadas para familias, escuelas y empresas."), body, lang=lang)


# ---------------------------------------------------------------- Spanish inner pages (es/...)
# Same facts as the English pages. John reviews all Spanish wording.
SCHOOL_FEATURES_ES = [
    ("kit", "Equipo de vanguardia", "Una unidad todo en uno con dispositivos de monitoreo de salud a distancia: monitores de ritmo cardíaco, presión arterial y nivel de oxígeno, otoscopio, estetoscopio y más."),
    ("glove", "Instalación completa", "ESE Telehealth proporciona todo el equipo, lo instala, capacita a su personal y ofrece soporte técnico las 24 horas después de la entrega."),
    ("video", "Consultas virtuales", "El video seguro en ambos sentidos y el monitoreo de salud a distancia le dan a su escuela acceso en vivo a una enfermera practicante."),
    ("file", "Expediente médico electrónico", "Los expedientes de salud de los estudiantes se crean en formato electrónico y acompañan al estudiante de un grado a otro o a otros distritos participantes."),
    ("bell", "Notificaciones electrónicas", "Los padres reciben avisos cuando atienden a su hijo o hija, sobre recetas y seguimientos, y pueden hablar con una enfermera después del horario escolar."),
]
PERIPHERALS_ES = ["Otoscopio", "Dermatoscopio", "Estetoscopio", "Monitor de presión arterial", "Báscula", "Termómetro", "Oxímetro de pulso"]
FAQ_SCHOOL_ES = [
    ("¿Quién decide si un estudiante necesita una consulta de telesalud?", "La enfermera escolar o el asistente médico hace una evaluación breve para ver si el estudiante califica para una consulta según los protocolos aprobados por ESE y la escuela."),
    ("¿Cómo sabré si atendieron a mi hijo o hija en la escuela?", "Antes de cualquier consulta, la enfermera escolar se comunica con el padre, la madre o el tutor legal para obtener su consentimiento verbal. El portal del paciente está disponible las 24 horas para revisar el diagnóstico y la nota completa del caso."),
    ("¿Puede un padre o una madre estar presente en la consulta?", "Sí. La enfermera le avisa primero y usted decide: recoger a su hijo o hija y ver a su médico de atención primaria, unirse a la consulta de telesalud, o dejar que la enfermera siga sin usted."),
    ("¿Se entregan recetas en la escuela?", "No. Las recetas se envían a la farmacia local que aparece en el perfil de su hijo o hija, listas para recogerlas."),
    ("¿El estudiante necesita una cita?", "No. La enfermera escolar está disponible durante el horario escolar y se puede contactar a nuestras enfermeras practicantes casi de inmediato."),
    ("¿Puedo llevar a un estudiante enfermo a la escuela para que lo atiendan?", "Eso lo decide cada distrito escolar. Donde el distrito lo permite, ESE Telehealth lo atenderá."),
    ("¿Qué son los periféricos y cómo se usan?", "Los periféricos son dispositivos médicos en las escuelas participantes: " + ", ".join(p.lower() for p in PERIPHERALS_ES) + ". Por video, la enfermera practicante guía a la enfermera o al asistente de la escuela para usarlos y examinar al estudiante, igual que en un consultorio."),
]
BIZ_FEATURES_ES = [
    ("piggy", "Ahorro en salud", "Reduzca los costos de salud para empleadores y empleados. Sin reclamos de seguro. Sin deducibles."),
    ("chart", "Más productividad", "Menos visitas al médico y menos días de enfermedad, con empleados más sanos y productivos."),
    ("puzzle", "Planes flexibles", "A diferencia de otros proveedores de telesalud, ESE Telehealth crea un plan a la medida de sus necesidades."),
    ("kit", "Soporte en su sitio", "Instalamos periféricos en su sitio para ayudar a diagnosticar mejor a los pacientes, y le damos a su equipo el soporte técnico para manejarlos."),
    ("bell", "Notificaciones electrónicas", "Los pacientes reciben avisos cuando se programa una consulta, sobre recetas y seguimientos, y pueden hablar con una enfermera después del horario de trabajo."),
]
# General questions on the Spanish FAQ page: the same ones, in the same order, as FAQ_GENERAL_KEEP.
_ES = dict(FAQ_ES)
FAQ_GENERAL_ES = [
    ("¿Qué es la telesalud?", _ES["¿Qué es la telesalud?"]),
    ("¿Por qué se usa la telesalud?", "Los horarios de trabajo, vivir en una zona rural y la falta de transporte dificultan recibir atención médica. La telesalud elimina esos obstáculos y reduce los viajes a las citas, para que los pacientes reciban atención más rápido. También es económica, rápida y flexible."),
    *[(q, _ES[q]) for q in ("¿Cómo me inscribo en ESE Telehealth?", "¿Quién atiende al paciente?", "¿Cuánto cuesta?",
                            "¿Puedo pagar con una cuenta de ahorros para la salud (HSA)?", "¿Qué necesito para mi consulta virtual?",
                            "¿Se necesitan registros médicos en el momento de la consulta?", "Si tengo una pregunta sobre una consulta, ¿a quién llamo?")],
    ("¿Cómo actualizo mi historial médico?", "Actualícelo en línea con la frecuencia que necesite, incluidos medicamentos, alergias y diagnósticos nuevos, igual que lo haría en cualquier consultorio médico."),
    ("¿Cómo se mantienen seguros los registros médicos?", _ES["¿Cómo se mantienen seguros los registros médicos?"]),
    ("¿Por qué es mejor la telesalud que ir al consultorio?", "Lo pueden atender de inmediato, en lugar de manejar hasta un consultorio sin cita. No se expone a otras enfermedades ni contagia la suya. En muchos casos también cuesta menos."),
    ("¿Se requiere un examen anual en persona?", "Su proveedor de telesalud debe hacer esfuerzos diligentes para que un médico, un asistente médico (PA) o una enfermera de práctica avanzada (APRN) con licencia en Georgia lo examine en persona al menos una vez al año. Recomendamos que cada paciente haga seguimiento con su médico de atención primaria y con los especialistas que sean médicamente necesarios."),
    ("¿Cómo se hace el seguimiento?", _ES["¿Cómo se hace el seguimiento?"]),
]
SUPPORT_FAQ_ES = [qa for qa in FAQ_ES if qa[0].startswith(("¿Cuánto cuesta", "¿Hay ayuda con los copagos", "¿Puedo pagar con una cuenta", "Si tengo una pregunta"))]


def steps_es_html():
    return '<div class="grid g4 steps">' + "".join(
        f'<div class="step"><div class="n">{i}</div><h3>{E(t)}</h3><p>{E(d)}</p></div>' for i, (t, d) in enumerate(STEPS_ES, 1)) + "</div>"


def cards_es(items):
    return '<div class="grid g3">' + "".join(
        f'<div class="card"><span class="tile">{icon(i)}</span><h3>{E(t)}</h3><p>{E(d)}</p></div>' for i, t, d in items) + "</div>"


def es_care(look):
    body = page_hero("Atención inmediata y medicina familiar", "Atención para lo que le molesta hoy, y cada día después.",
                     "¿Tiene un problema por el que normalmente iría al consultorio? Quédese en casa y vea a nuestros profesionales en su teléfono o computadora. ¿No tiene teléfono inteligente ni computadora? Podemos atenderlo con una simple llamada.")
    body += f"""<section id="inmediata"><div class="wrap split" style="align-items:start">
<div><span class="chip">Atención inmediata</span><h2 style="margin:14px 0 16px">¿Fiebre, dolores y molestias?</h2>
<p class="section-text">Estos son solo algunos de los problemas de salud comunes que tratamos por telesalud. Una enfermera practicante certificada en EE. UU. lo atiende de forma individual y le receta medicamentos si es necesario, enviados a la farmacia local que usted elija.</p>
<div class="ctas"><a class="btn btn-primary" href="es/{P['visit']}">Empezar una consulta médica{icon('arrow')}</a></div></div>
<div class="panel"><h3 style="margin-bottom:16px">Lo que tratamos</h3><ul class="ticks cols2">{''.join(f'<li>{E(t)}</li>' for t in TREATS_ES)}</ul></div>
</div></section>
<section id="familiar" class="alt"><div class="wrap">
{sec_head('Medicina familiar', 'Atención para la persona completa.', 'Nuestros profesionales atienden a la persona completa, con atención continua para niños en edad escolar y adultos de todos los géneros. Usted recibe atención individual, desde la prevención hasta las enfermedades comunes.')}
{cards_es([('leaf', 'Atención preventiva', 'Chequeos de rutina para mantenerlo sano, no solo para curarlo.'),
           ('chart', 'Evaluación de riesgos de salud', 'Conozca sus riesgos y a qué debe prestar atención.'),
           ('user', 'Consejería para un estilo de vida sano', 'Orientación personalizada para mantenerse sano.')])}
</div></section>
<section><div class="wrap split">
<div><span class="chip">Salud mental</span><h2 style="margin:14px 0 16px">¿Necesita hablar con alguien?</h2>
<p class="section-text">A veces la vida se siente fuera de control. Si busca terapia, o tiene ansiedad, depresión o enojo, nuestra práctica hermana ESE Mental Health puede ayudarle desde donde se sienta más cómodo.</p>
<div class="ctas">{a(L['mh_es'], 'Visitar ESE Mental Health', 'btn btn-primary', 'arrow')}</div></div>
<div class="panel"><h3 style="margin-bottom:14px">Lo que necesita para una consulta</h3><ul class="ticks"><li>Una cámara web</li><li>Un micrófono</li><li>Acceso a internet</li><li>O solo su teléfono o tableta</li></ul></div>
</div></section>
{cta_band('¿Listo para programar su cita?', 'Llene nuestro formulario y lo llamaremos, por lo general en menos de 10 minutos.', ('es/start/index.html', 'Reservar una consulta'))}"""
    return page(look, "es/care/index.html", "Atención inmediata y medicina familiar | ESE Telehealth",
                "Telesalud para gripe, infección de garganta, sarpullidos, alergias, lesiones menores y más, además de medicina familiar preventiva.", body, lang="es")


def es_schools(look):
    body = page_hero("Telesalud para escuelas", "Mejor acceso y calidad de atención, sin salir de la escuela.",
                     "Reduzca el tiempo que padres, estudiantes y personal pasan fuera del trabajo y la escuela con consultas virtuales en tiempo real con profesionales médicos.")
    body += f"""<section><div class="wrap split">
<div><span class="chip">Un programa completo</span><h2 style="margin:14px 0 16px">Uniendo las escuelas con una atención médica accesible.</h2>
<p>ESE Telehealth les da a las escuelas una plataforma completa: instalamos el equipo y los programas en sus escuelas y agregamos los recursos para operar un programa de telesalud seguro.</p>
<p>El acceso inmediato a enfermeras practicantes reduce la carga administrativa de la salud estudiantil. Los estudiantes vuelven antes al salón y se mantienen más sanos, lo que apoya el aprendizaje y el financiamiento de la escuela. Los padres reciben avisos en vivo de las consultas y pasan menos tiempo fuera del trabajo.</p>
<div class="ctas"><a class="btn btn-primary" href="es/{P['demo']}">Solicitar una demostración{icon('arrow')}</a><a class="btn btn-ghost" href="es/faq/index.html">Leer las preguntas frecuentes</a></div>
<div style="margin-top:24px">{video_tile(L['schoolvideo'], 'Vea cómo funciona en las escuelas (video en inglés)')}</div></div>
<div class="panel"><h3 style="margin-bottom:6px">Cómo funciona una consulta en la escuela</h3>
<ul class="ticks" style="margin-top:16px">
<li>La enfermera escolar o el asistente médico hace una evaluación breve según los protocolos aprobados por ESE y la escuela.</li>
<li>La enfermera pide el consentimiento del padre, la madre o el tutor antes de cualquier consulta. Los padres pueden recoger al estudiante, unirse a la consulta o dejar que siga.</li>
<li>Una enfermera practicante examina al estudiante por video y guía a la enfermera con los dispositivos médicos.</li>
<li>Las recetas van a la farmacia local de la familia. La nota completa del caso está en el portal del paciente las 24 horas.</li></ul>
<p class="privacy" style="margin-top:18px">{PRIVACY_ES}</p></div>
</div></section>
<section class="alt"><div class="wrap">
{sec_head('Lo que reciben las escuelas', 'Todo lo que necesita para operarlo.')}
{cards_es(SCHOOL_FEATURES_ES)}
</div></section>
<section><div class="wrap split" style="align-items:start">
<div><span class="chip">Periféricos</span><h2 style="margin:14px 0 16px">Como en un consultorio, por video.</h2><p>Los periféricos son dispositivos médicos en las escuelas participantes. La enfermera practicante guía a la enfermera o al asistente de la escuela para usarlos y examinar al estudiante.</p></div>
<ul class="pill-list" style="align-self:center">{''.join(f'<li>{E(p)}</li>' for p in PERIPHERALS_ES)}</ul>
</div></section>
<section><div class="wrap split" style="align-items:start">
<div>{sec_head('Preguntas sobre la escuela', 'Preguntas de padres y personal.')}</div>
{faq_html(FAQ_SCHOOL_ES, open_first=True)}
</div></section>
{cta_band('$20,000 para telesalud mental estudiantil', "El presupuesto estatal de Georgia para el año fiscal 2026 (HB 68) otorga a cada escuela pública intermedia y secundaria $20,000 para telesalud mental estudiantil. Nuestra práctica hermana ESE Mental Health está incluida en la Lista de Proveedores de Telesalud del Departamento de Educación de Georgia (GaDOE) para servicios de salud mental estudiantil y pone a terapeutas con licencia a una videollamada de distancia de sus estudiantes, y también de sus maestros.", (L['mh_es'], 'Ver ESE Mental Health para escuelas'))}
{cta_band('¿Quiere ver una demostración?', 'Vea cómo funciona ESE Telehealth en la enfermería de una escuela.', ('es/' + P['demo'], 'Solicitar una demostración'), ('es/start/index.html', 'Reservar una consulta como paciente'))}"""
    return page(look, "es/schools/index.html", "Telesalud para escuelas | ESE Telehealth",
                "Telesalud escolar completa para Georgia: equipo, instalación, capacitación, soporte técnico las 24 horas y acceso en vivo a una enfermera practicante.", body, lang="es", faq=FAQ_SCHOOL_ES)


def es_business(look):
    body = page_hero("Telesalud para empresas", "Opciones flexibles para sus empleados.",
                     "ESE Telehealth se especializa en beneficios para pequeñas y medianas empresas. Ofrezca a sus empleados el beneficio de la telesalud y reduzca el ausentismo y la rotación de personal.")
    body += f"""<section><div class="wrap split">
<div><span class="chip">Ahorro en salud para usted</span><h2 style="margin:14px 0 16px">Menos ausencias y mejor atención.</h2>
<p class="section-text">Con acceso las 24 horas a médicos y enfermeras practicantes certificados, sus empleados reciben la atención que necesitan en cualquier momento y lugar. Eso significa menos días de enfermedad, empleados más sanos y ahorros para usted y su equipo.</p>
<div class="ctas"><a class="btn btn-primary" href="es/{P['demo']}">Programar una demostración{icon('arrow')}</a><a class="btn btn-ghost" href="es/start/index.html">Reservar una consulta</a></div></div>
<div class="panel"><h3 style="margin-bottom:14px">¿Por qué ESE Telehealth?</h3><ul class="ticks"><li>Sin reclamos de seguro. Sin deducibles.</li><li>Un plan a la medida de su empresa</li><li>Equipo instalado en su sitio, con soporte técnico</li><li>Una enfermera con quien hablar después del horario de trabajo</li></ul></div>
</div></section>
<section class="alt"><div class="wrap">
{sec_head('Lo que recibe', 'Hecho para pequeñas y medianas empresas.')}
{cards_es(BIZ_FEATURES_ES)}
</div></section>
{cta_band('¿Quiere programar una demostración?', 'Cuéntenos sobre su equipo y crearemos un plan que le funcione.', ('es/' + P['demo'], 'Programar una demostración'), ('es/faq/index.html', 'Leer las preguntas frecuentes'))}"""
    return page(look, "es/business/index.html", "Telesalud para empresas | ESE Telehealth",
                "Beneficios de telesalud para pequeñas y medianas empresas de Georgia: menos días de enfermedad, sin reclamos ni deducibles, planes a la medida y soporte en su sitio.", body, lang="es")


def es_start(look):
    body = page_hero("Comenzar", "¿Cómo podemos ayudarle hoy?",
                     f"Elija la opción que le corresponda. ¿Preguntas? Llame al <a href=\"{tel(PHONE)}\" style=\"font-weight:700\">{PHONE}</a>.")
    body += f"""<section><div class="wrap">
<div class="grid g2">
<a class="choice" href="es/{P['visit']}"><span class="tile">{icon('steth')}</span><h2>Me siento enfermo</h2><p>Me siento mal y tengo síntomas.</p><span class="more">Empezar una consulta médica{icon('arrow')}</span></a>
<a class="choice" href="{L['mh_es']}" target="_blank" rel="noopener"><span class="tile">{icon('chat')}</span><h2>Quiero hablar con alguien</h2><p>Busco terapia o tengo ansiedad, depresión o enojo. A través de ESE Mental Health.</p><span class="more">Ir a ESE Mental Health{icon('arrow')}</span></a>
<a class="choice" href="es/{P['employee']}"><span class="tile">{icon('brief')}</span><h2>Trabajo para Door Controls USA</h2><p>Registro de empleados para una consulta médica.</p><span class="more">Registro de empleados{icon('arrow')}</span></a>
<a class="choice" href="es/{P['otherforms']}"><span class="tile">{icon('file')}</span><h2>Otros formularios médicos</h2><p>Formularios que nuestro personal le pidió llenar.</p><span class="more">Abrir otros formularios{icon('arrow')}</span></a>
</div>
<div class="grid g2" style="margin-top:22px">
<a class="contact-card" href="{L['portal']}" target="_blank" rel="noopener"><span class="tile">{icon('user')}</span><span><small>¿Ya es paciente?</small><b>Abrir el portal del paciente</b></span></a>
<a class="contact-card" href="es/forms/index.html"><span class="tile">{icon('file')}</span><span><small>¿Busca otro formulario?</small><b>Ver todos los formularios</b></span></a>
</div>
</div></section>
<section class="alt flush"><div class="wrap">
{sec_head('Qué sigue', 'Después de enviar el formulario.')}
{steps_es_html()}
</div></section>"""
    return page(look, "es/start/index.html", "Comenzar | ESE Telehealth", "Empiece una consulta médica, una consulta de terapia, o llene otros formularios médicos.", body, lang="es")


def es_support(look):
    body = page_hero("Ayuda y pagos", "Estamos para ayudarle, las 24 horas.",
                     "Nuestro equipo de soporte técnico está disponible las 24 horas para que su consulta de telesalud salga bien. Comuníquese con nosotros para cualquier pregunta sobre una consulta, la tecnología, su seguro o una factura.")
    body += f"""<section><div class="wrap">
<div class="grid g2">
<a class="contact-card" href="{tel(PHONE_VISIT)}"><span class="tile">{icon('phone')}</span><span><small>Ayuda y preguntas sobre una consulta ({hours_span("es")})</small><b>{PHONE_VISIT}</b></span></a>
<a class="contact-card" href="{tel(PHONE)}"><span class="tile">{icon('phone')}</span><span><small>Preguntas generales</small><b>{PHONE}</b></span></a>
<a class="contact-card" href="mailto:{EMAIL}"><span class="tile">{icon('mail')}</span><span><small>Escríbanos</small><b>{EMAIL}</b></span></a>
<div class="contact-card"><span class="tile">{icon('fax')}</span><span><small>Fax</small><b>{FAX}</b></span></div>
</div>
<div class="ctas"><a class="btn btn-primary" href="es/{P['supportform']}">Enviar una solicitud de ayuda{icon('arrow')}</a><a class="btn btn-ghost" href="es/contact/index.html">Todas las formas de contactarnos</a></div>
</div></section>
<section id="pagar" class="band-sec flush"><div class="wrap"><div class="band">
<div><h2>Quick Pay</h2><p style="font-size:1.1rem;margin:.6em 0 0">Pague su factura de ESE Telehealth en línea en un par de minutos. ¿Preguntas sobre el formulario? Llame al {PHONE}.</p></div>
<div class="ctas" style="margin-top:0"><a class="btn btn-primary" href="es/{P['quickpay']}">Pagar una factura{icon('arrow')}</a></div>
</div></div></section>
<section class="flush"><div class="wrap split" style="align-items:start">
<div>{sec_head('Facturación', 'Cómo funcionan los pagos.')}</div>
{faq_html(SUPPORT_FAQ_ES, open_first=True)}
</div></section>"""
    return page(look, "es/support/index.html", "Ayuda y pagos | ESE Telehealth", "Ayuda las 24 horas por teléfono o correo, y pague una factura en línea con Quick Pay.", body, lang="es", faq=SUPPORT_FAQ_ES)


PAGES = {"index.html": home, "care.html": care, "schools.html": schools, "business.html": business,
         "start.html": start, "support.html": support, "faq.html": faq,
         P["about"]: lambda lk: about_page(lk), P["contact"]: lambda lk: contact_page(lk), P["demo"]: lambda lk: demo_page(lk),
         P["forms"]: lambda lk: forms_hub(lk),
         "es/index.html": home_es, "es/care/index.html": es_care, "es/schools/index.html": es_schools,
         "es/business/index.html": es_business, "es/start/index.html": es_start, "es/support/index.html": es_support,
         "es/faq/index.html": lambda lk: faq(lk, "es"),
         "es/" + P["about"]: lambda lk: about_page(lk, "es"), "es/" + P["contact"]: lambda lk: contact_page(lk, "es"),
         "es/" + P["demo"]: lambda lk: demo_page(lk, "es"), "es/" + P["forms"]: lambda lk: forms_hub(lk, "es")}
for _k in ("visit", "employee", "otherforms", "supportform", "quickpay"):
    PAGES[P[_k]] = (lambda k: lambda lk: form_page(lk, k))(_k)
    PAGES["es/" + P[_k]] = (lambda k: lambda lk: form_page(lk, k, "es"))(_k)
BUILT = set(PAGES)


def slug(n):
    return "look-" + LOOKS[n]["label"].lower()


def chooser():
    def card(n):
        lk = LOOKS[n]
        return f"""<a class="look" href="{slug(n)}/index.html">
<img src="assets/{slug(n)}.jpg" alt="Look {lk['label']} home page" loading="lazy" onerror="this.style.display='none'">
<div><small>Look {lk['label']}</small><h2>{E(lk['name'])}</h2><p>{E(lk['blurb'])}</p><span>Open look {lk['label']} →</span></div></a>"""
    round2 = [n for n in LOOKS if n > 3]
    cards_html = ('<h2 class="round">Round 2: closer to Look 1</h2><div class="grid">' + "".join(card(n) for n in round2) + "</div>"
                  '<h2 class="round">Round 1</h2><div class="grid">' + "".join(card(n) for n in LOOKS if n <= 3) + "</div>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ESE Telehealth website: choose a look</title><meta name="robots" content="noindex, nofollow"><link rel="icon" href="assets/logo.png">
<style>
body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:#eef3f9;color:#13243b}}
.wrap{{width:min(1240px,100% - 40px);margin:0 auto;padding:40px 0 60px}}
header{{display:flex;align-items:center;gap:20px;flex-wrap:wrap}}header img{{height:56px}}
h1{{margin:0;font-size:1.8rem}}.sub{{color:#51627a;max-width:70ch;margin:10px 0 30px}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}}@media(max-width:900px){{.grid{{grid-template-columns:1fr}}}}
.look{{background:#fff;border-radius:18px;overflow:hidden;text-decoration:none;color:inherit;box-shadow:0 20px 40px -30px rgba(11,37,69,.5);display:flex;flex-direction:column;transition:.15s}}
.look:hover{{transform:translateY(-4px);box-shadow:0 30px 50px -30px rgba(11,37,69,.6)}}
.look img{{width:100%;height:420px;object-fit:cover;object-position:top;border-bottom:1px solid #e3e9f1}}
.look div{{padding:20px 22px 24px;display:flex;flex-direction:column;gap:6px;flex:1}}.look small{{font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#1d5fbf}}
.look h2{{margin:0;font-size:1.35rem}}.look p{{margin:0;color:#51627a;flex:1}}.look span{{font-weight:700;color:#1d5fbf;margin-top:8px}}
.round{{font-size:1.15rem;margin:34px 0 14px;color:#1d5fbf}}.note{{margin-top:30px;background:#fff;border-radius:14px;padding:18px 22px;color:#51627a;font-size:.95rem}}
</style></head><body><div class="wrap">
<header><img src="assets/logo.png" alt="ESE Telehealth"><div><h1>New esetelehealth.com: pick a look</h1></div></header>
<p class="sub">Same seven pages and the same words in every look (home, Our Care, For Schools, For Businesses, FAQ, Support &amp; Pay, Get Started). All text, prices, phone numbers and links come from the live esetelehealth.com. Every link to a form, the patient portal or Quick Pay goes to the real one. Test copy on Cloudflare Pages, not the live site.</p>
{cards_html}
<p class="note">Mockup only. When a look is picked, it becomes its own site on Cloudflare Pages; the live esetelehealth.com on Flywheel stays as it is until we switch it over together.</p>
</div></body></html>
"""


def clean_links(html_text, cur, root=False):
    """Internal links become relative to the page (cur), so the site works on the workers.dev preview, at the root of
    www.esetelehealth.com, or under any folder. The 404 page is served at any depth, so it uses root links (root=True).
    A link to a page that isn't built stops the build."""
    import posixpath
    here = url_of(cur)
    base = here if here.endswith("/") else here.rsplit("/", 1)[0] + "/"

    def conv(m):
        attr, val = m.group(1), m.group(2)
        if re.match(r"(https?:|mailto:|tel:|#|data:|/)", val):
            return m.group(0)
        path, _, frag = val.partition("#")
        if path in BUILT:
            target = url_of(path)
        elif path.startswith("assets/") or path == "site.css":
            target = "/" + path
        else:
            raise SystemExit(f"Broken internal link on {cur}: {val}")
        if root:
            out = target
        else:
            out = posixpath.relpath(target, base)
            if out == ".":
                out = "./"
            elif target.endswith("/"):
                out += "/"
        return f'{attr}="{out}{"#" + frag if frag else ""}"'
    out = re.sub(r'\b(href|src)="([^"]*)"', conv, html_text)
    # Help & FAQ panel: data-help-next="page|label" on the FAQ page
    return re.sub(r'(data-help-next)="([^"|]*)\|', lambda m: re.sub(r'"$', "|", conv(m)) if not m.group(2).startswith("tel:") else m.group(0), out)


def not_found(look):
    body = page_hero("Page not found", "We couldn't find that page.",
                     f"It may have moved when we rebuilt our website. Try the menu above, or call us at <a href=\"{tel(PHONE)}\" style=\"font-weight:700\">{PHONE}</a>.")
    body += f"""<section><div class="wrap"><div class="ctas"><a class="btn btn-primary" href="index.html">Go to the home page{icon('arrow')}</a><a class="btn btn-ghost" href="start.html">Book a visit</a></div></div></section>"""
    return re.sub(r'<link rel="canonical" href="[^"]*">\n?', "", page(look, "404.html", "Page not found | ESE Telehealth", "This page could not be found.", body))


def llms_txt():
    lines = [
        "# ESE Telehealth", "",
        f"> {TAGLINE} Video visits with board-certified nurse practitioners (supervised by physicians) for everyday illness, family medicine and wellness, for patients anywhere in Georgia, plus turn-key telehealth programs for K-12 schools and small and mid-sized businesses.", "",
        "## Key facts",
        "- Price: $65 for the first visit, $45 for later visits, or the insurance copay (ESE Telehealth works with most major insurance plans and bills the insurance).",
        "- ESE has a copay assistance program that lowers out-of-pocket costs for patients who qualify.",
        "- After the online form, our team calls back usually in under 10 minutes; most sick visits are within about 2 hours, and most therapy and medication appointments can be scheduled within 24 to 48 hours.",
        "- Prescriptions go to the patient's chosen local pharmacy. Controlled substances are prescribed only when the law, our practice policy and the provider's clinical judgment allow it.",
        "- 100% HIPAA-compliant platform. Works on a phone, tablet or computer. " + PRIVACY,
        f"- Phone {PHONE} (general), {PHONE_VISIT} (support and questions about a visit). Office hours {HOURS}. Fax {FAX}. Email {EMAIL}.",
        f"- Office: {OFFICE[0]}, {OFFICE[1]}, {OFFICE[2]} {OFFICE[3]}. Mail: {MAIL[0]}, {MAIL[1]}, {MAIL[2]} {MAIL[3]}.",
        "- English and Spanish forms.",
        "- In a crisis, call or text 988 (Suicide & Crisis Lifeline). In an emergency, call 911.",
        "- Mental health counseling is offered through the sister practice ESE Mental Health (esementalhealth.com).", "",
        "## Pages",
    ]
    names = {"index.html": "Home", "care.html": "Acute care & family medicine: what we treat", "schools.html": "Telehealth for schools: equipment, installation, school FAQ",
             "business.html": "Telehealth for businesses", "start.html": "Book a visit: pick the right form", "support.html": "Support and Quick Pay", "faq.html": "Frequently asked questions",
             P["about"]: "About ESE Telehealth", P["contact"]: "Contact: phones, email, fax, addresses, office hours", P["demo"]: "Request a demo (schools and businesses)",
             P["forms"]: "All forms", P["visit"]: "Medical visit registration", P["employee"]: "Door Controls USA employee registration",
             P["otherforms"]: "Other medical forms", P["supportform"]: "Support request", P["quickpay"]: "Quick Pay: pay a bill"}
    for f in PAGES:
        if not f.startswith("es/"):
            lines.append(f"- [{names[f]}]({SITE_URL}{url_of(f)})")
    lines += ["", "## En español"]
    for f in PAGES:
        if f.startswith("es/"):
            en = TWINS_BACK.get(f)
            lines.append(f"- [{names.get(en, 'Inicio en español') if en else 'Inicio en español'} (español)]({SITE_URL}{url_of(f)})")
    lines += ["", "## Optional", f"- [Patient portal]({L['portal']})", f"- [ESE Mental Health (therapy, sister practice)]({L['mh']})", ""]
    return "\n".join(lines)


def main():
    import datetime
    check_twins()
    if OUT.exists():
        shutil.rmtree(OUT)
    assets = OUT / "assets"
    assets.mkdir(parents=True)
    for f in ("logo.png", "logo-white.png", "hero.jpg", "help-faq.css", "help-faq.js"):
        shutil.copy2(SRC / f, assets / f)
    look = LIVE_LOOK
    (OUT / "site.css").write_text(BASE_CSS + (BLEND2_CSS if look == 7 else CSS[look] + TAIL_CSS + (BLUE_CSS if look == 1 else "")), encoding="utf-8")
    for name, fn in PAGES.items():
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(clean_links(fn(look), name), encoding="utf-8")
    (OUT / "404.html").write_text(clean_links(not_found(look), "404.html", root=True), encoding="utf-8")

    today = datetime.date.today().isoformat()
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{SITE_URL}{p}</loc><lastmod>{today}</lastmod></url>\n" for p in map(url_of, PAGES)) + "</urlset>\n", encoding="utf-8")
    if STAGING:
        robots = "# Staging copy: keep all crawlers out until launch (STAGING in build.py).\nUser-agent: *\nDisallow: /\n"
    else:
        robots = f"# Search engines and AI assistants are welcome.\nUser-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
    (OUT / "robots.txt").write_text(robots, encoding="utf-8")
    (OUT / "llms.txt").write_text(llms_txt(), encoding="utf-8")

    headers = ["/*", "  X-Content-Type-Options: nosniff", "  Referrer-Policy: strict-origin-when-cross-origin",
               "  X-Frame-Options: SAMEORIGIN", "  Permissions-Policy: camera=(), microphone=(), geolocation=()"]
    if STAGING:
        headers.append("  X-Robots-Tag: noindex, nofollow")
    headers += ["", "/assets/*", "  Cache-Control: public, max-age=604800", ""]
    (OUT / "_headers").write_text("# Written by build.py\n" + "\n".join(headers), encoding="utf-8")
    # Old WordPress addresses -> new pages, so links and bookmarks keep working after the DNS move.
    # (From the live site's menus, footer and posts, read Dec 21 2026.) Each path is listed with and without "/".
    def both(old, new):
        return [(old, new), (old + "/", new)]
    redirects = []
    for old, new in [
        ("/acute-care-family-medicine", "/care"), ("/telehealth-for-schools", "/schools"), ("/telehealth-for-business", "/business"),
        ("/schools-explainer", "/schools"), ("/ese-telehealth-presence", "/schools"), ("/testimonials", "/about-us/"),
        ("/quick-pay", "/forms/quick-pay/"), ("/sickform", "/start"), ("/registration", "/forms/visit/"),
        ("/businesses-registration", "/forms/employee/"), ("/requestout", "/forms/medical-forms/"),
        ("/newpatient", "/forms/visit/"), ("/new-patient", "/forms/visit/"), ("/services", "/care"), ("/about", "/about-us/"),
        ("/contact-us", "/contact/"), ("/demo", "/request-a-demo/"), ("/support-request", "/forms/support-request/"),
        ("/blog", "/"), ("/category/school-telehealth", "/schools"), ("/category/telehealth-for-business", "/business"),
        ("/author/randybrightman", "/about-us/"),
        # the 4 old blog posts (not moved; see HANDOFF.md)
        ("/lake-oconee-academys-partnership-with-ese-telehealth-sees-positive-results", "/schools"),
        ("/8-ways-school-based-telemedicine-helps-kids", "/schools"),
        ("/dooly-county-high-school-uses-telehealth-to-maximize-time-students-spend-in-school", "/schools"),
        ("/ultimate-guide-to-using-telehealth-in-georgia", "/business"),
        # Spanish short paths
        ("/es/newpatient", "/es/forms/visit/"), ("/es/about", "/es/about-us/"), ("/es/contact-us", "/es/contact/"),
    ]:
        redirects += both(old, new)
    redirects += [("/feed", "/"), ("/feed/", "/"), ("/wp-login.php", "/"), ("/wp-admin", "/"), ("/wp-admin/", "/")]
    (OUT / "_redirects").write_text("# Written by build.py: old esetelehealth.com (WordPress) addresses\n"
                                    + "".join(f"{a_} {b_} 301\n" for a_, b_ in redirects), encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}: look {LOOKS[look]['label']} ({LOOKS[look]['name']}), {len(PAGES)} pages + 404, "
          f"sitemap, robots ({'staging: blocked' if STAGING else 'open'}), llms.txt, _headers, _redirects")


if __name__ == "__main__":
    main()
