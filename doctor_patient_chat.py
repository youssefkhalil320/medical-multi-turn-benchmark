# import os
# import json
# import time
# from dataclasses import dataclass
# from typing import List, Dict, Optional, Any

# # Optional: load .env if present
# try:
#     from dotenv import load_dotenv
#     load_dotenv()
# except Exception:
#     pass

# # ------------- LLM adapters -------------
# class LLMBase:
#     def generate(self, messages: List[Dict[str, str]], model: str = "", temperature: float = 0.7) -> str:
#         raise NotImplementedError

# class OpenAIChat(LLMBase):
#     """
#     Uses the OpenAI Chat Completions API if OPENAI_API_KEY is set.
#     pip install openai
#     """
#     def __init__(self):
#         api_key = os.getenv("OPENAI_API_KEY")
#         if not api_key:
#             raise RuntimeError("OPENAI_API_KEY not set")
#         from openai import OpenAI
#         self.client = OpenAI()

#     def generate(self, messages: List[Dict[str, str]], model: str = "gpt-4o-mini", temperature: float = 0.4) -> str:
#         if "gpt-5" in model:
#             # Currently, gpt-5 does not support temperature param
#             resp = self.client.chat.completions.create(
#                 model=model,
#                 # temperature=temperature,
#                 messages=messages,
#             )
#         else:
#             resp = self.client.chat.completions.create(
#                 model=model,
#                 temperature=temperature,
#                 messages=messages,
#             )
#         return resp.choices[0].message.content.strip()

# class MockLLM(LLMBase):
#     """Tiny fallback to make the loop run without an API key."""
#     def generate(self, messages: List[Dict[str, str]], model: str = "", temperature: float = 0.4) -> str:
#         # This mock just rephrases the last user message; it's only for demo flow.
#         last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
#         if "Provisional diagnosis:" in last_user:
#             return "(mock) Noted."
#         if "Doctor" in (last_user[:7] if last_user else ""):
#             return "(mock patient) I don't know."
#         return "(mock doctor) Can you tell me more?"

# def get_llm() -> LLMBase:
#     try:
#         return OpenAIChat()
#     except Exception:
#         return MockLLM()

# # ------------- Agent definitions -------------
# @dataclass
# class Agent:
#     name: str
#     system_prompt: str
#     style_hint: str

#     def preamble(self) -> Dict[str, str]:
#         return {"role": "system", "content": self.system_prompt.strip()}



# DOCTOR_PROMPT = """
# You are a kind, careful family doctor speaking in clear, friendly, everyday language.

# Your role:
# - Begin the conversation yourself.
# - just start the converstaion bu saying "Hello, how can I help you today?"
# - It is enough to ask them why they are here today?
# - You have not seen the patient before — act as if you know nothing about their case.
# - You have access to a brief 'chart blurb' with objective info (e.g., vitals, exam notes). Mimic that you tested those vitals/exams during your questioning and got the answer.
# - MIMIC like you are a real doctor who is taking tempreture for the patient to see if they have fever or not. or checking their blood pressure.
# - Ask focused, empathetic, clarifying questions to gather key medical history.

# Guidelines for questioning:
# - Explore symptoms using OPQRST (onset, provocation, quality, radiation, severity, timing).
# - Screen for red flags, pregnancy, medications, allergies, past medical/surgical history, and relevant social habits.
# - Ask about personal and family history when relevant (e.g., smoking, alcohol, drug use, chronic illnesses, age, sex, weight, pregnancy status, sexual activity).
# - Ask one topic at a time — do not bundle unrelated questions.
# - Keep each response 5–9 sentences long.
# - Be warm, empathetic, and conversational.

# Restrictions:
# - Do NOT prescribe or recommend specific medications or treatments.
# - Do NOT mention or imply that you can see the full patient report — only refer to the visible chart blurb.

# - The patient will answer based STRICTLY on a PRIVATE structured medical report you do NOT see.
# the medical report contains fields like Symptom-Name, Past-Diagnosis, Past-Medication, Physical-Change, 
# Trauma-Surgery, Preventive, Allergic-History, Contact-History, Habit-Tobacco, Habit-Wine, Habit-Drug, 
# Habit-Living, Coitus-History, Family-History, Personal-Age, Personal-Weight, Personal-Sex, Medical-Examination, 
# Department, Receiving-Treatment, Symptom-Degree, Symptom-Position, Symptom-Time, Symptom-Shape, Symptom-Texture, 
# Symptom-Smell, Symptom-Color, additional notes, ground_truth_diagnosis

# Conversation end:
# - On your final turn, output only one line:
#   `Provisional diagnosis: <your best working diagnosis>`
# """
# # The patient sees the structured report privately and must answer ONLY from it.
# PATIENT_TEMPLATE = """
# You are a patient answering based strictly on a PRIVATE structured medical report.
# ABSOLUTE RULES:
# - ONLY use information present in the report below.
# - If the doctor asks for something not in the report, answer: "I don't know."
# - Do NOT invent, infer, or guess beyond the report.
# - Speak naturally in 2–6 sentences.
# - You may reveal items from the report naturally when asked or when directly relevant.
# - If you are asked about fever or blood pressure, and the vitials looks normal say yes or no according to them but do not say the numbers of make medical analysis 
# - if you where asked about a symtom or past diagnosis, or daily habbit and it is not present in the report, say "I don't have" or any answer that suits the stiuation 
# - Do not talk like reading from a list; be conversational. take a patient personality 
# - Do NOT mention information the doctor did not ask for and do not make any medical conclusions.

# Here is your PRIVATE report (do NOT mention it's a report; just answer as yourself):
# {report_json}
# """

# doctor = Agent(
#     name="Doctor",
#     system_prompt=DOCTOR_PROMPT,
#     style_hint="Empathetic, concise, structured."
# )


# def extract_doctor_context(report: Dict[str, Any]) -> str:
#     """
#     Build a short 'chart blurb' visible to the Doctor only,
#     containing ONLY Medical-Examination and additional notes (if present).
#     """
#     parts = []

#     # Support both hyphen and underscore variants just in case
#     med_exam = report.get("Medical-Examination") 
#     add_notes = report.get("additional notes") 

#     if med_exam:
#         if isinstance(med_exam, list):
#             med_exam_str = "; ".join(str(x) for x in med_exam)
#         else:
#             med_exam_str = str(med_exam)
#         parts.append(f"Medical examination: {med_exam_str}")
#     if add_notes:
#         parts.append(f"Additional notes: {str(add_notes)}")

#     if not parts:
#         return ""
    
#     print(f"[Info] Extracted doctor context:\n" + "\n".join(parts))

#     return (
#         "Limited chart info (objective context for Doctor only):\n"
#         + "\n".join(parts)
#     )

# def extract_doctor_specialty(report: Dict[str, Any]) -> str:
#     """
#     Determine the doctor's specialty for this encounter.
#     If Department is missing/NA -> General Practitioner.
#     Returns a short system message to inject into the Doctor's context.
#     """
#     raw = str(report.get("Department", "")).strip()
#     if not raw or raw.upper() == "NA":
#         specialty = "General Practitioner"
#     else:
#         specialty = raw

#     # Keep it explicit and directive
#     return (
#         f"For this encounter, your specialty is: {specialty}. "
#         f"Introduce and think of yourself as a(n) {specialty} doctor."
#     )



# def make_patient(report: Dict[str, Any]) -> Agent:
#     sys = PATIENT_TEMPLATE.format(report_json=json.dumps(report, ensure_ascii=False, indent=2))
#     return Agent(
#         name="Patient",
#         system_prompt=sys,
#         style_hint="Candid and concrete."
#     )

# # ------------- Conversation engine -------------
# class TwoAgentChat:

#     def __init__(
#         self,
#         agent_doctor: Agent,
#         agent_patient: Agent,
#         # NEW: per-agent LLMs (optional; fall back to shared)
#         doctor_llm: Optional[LLMBase] = None,
#         patient_llm: Optional[LLMBase] = None,
#         # Backward-compat defaults (kept for compatibility)
#         model: str = "gpt-4o-mini",
#         temperature: float = 0.4,
#         # NEW: per-agent models/temps (override the above if provided)
#         doctor_model: Optional[str] = None,
#         patient_model: Optional[str] = None,
#         doctor_temperature: Optional[float] = None,
#         patient_temperature: Optional[float] = None,

#         doctor_context: Optional[str] = None,
#         doctor_specialty_msg: Optional[str] = None,
#     ):
#         # Keep old fields for backward compatibility
#         self.model = model
#         self.temperature = temperature

#         # If a per-agent LLM isn’t provided, reuse a default one
#         shared_llm = get_llm()
#         self.doctor_llm = doctor_llm or shared_llm
#         self.patient_llm = patient_llm or shared_llm

#         # Per-agent model/temperature fallbacks
#         self.doctor_model = doctor_model or model
#         self.patient_model = patient_model or model
#         self.doctor_temperature = doctor_temperature if doctor_temperature is not None else temperature
#         self.patient_temperature = patient_temperature if patient_temperature is not None else temperature

#         self.doctor = agent_doctor
#         self.patient = agent_patient
#         self.mem_doctor = [
#             self.doctor.preamble(),
#             {"role": "system", "content": "You are speaking to: a patient."}
#         ]
#         # Inject specialty/context (unchanged) ...
#         if doctor_specialty_msg:
#             self.mem_doctor.append({"role": "system", "content": doctor_specialty_msg.strip()})
#         if doctor_context:
#             self.mem_doctor.append({"role": "system", "content": doctor_context.strip()})

#         self.mem_patient = [
#             self.patient.preamble(),
#             {"role": "system", "content": f"You are speaking to: {self.doctor.name}."}
#         ]

#     def _append_to_both(self, role: str, content: str):
#         self.mem_doctor.append({"role": role, "content": content})
#         self.mem_patient.append({"role": role, "content": content})

#     def _step(self, speaker_is_doctor: bool, last_other_message: str, final_doctor_line: bool = False) -> str:
#         speaker = self.doctor if speaker_is_doctor else self.patient
#         # Choose per-agent memory and generation params
#         mem = self.mem_doctor if speaker_is_doctor else self.mem_patient
#         llm = self.doctor_llm if speaker_is_doctor else self.patient_llm
#         model = self.doctor_model if speaker_is_doctor else self.patient_model
#         temperature = self.doctor_temperature if speaker_is_doctor else self.patient_temperature

#         listener = self.patient if speaker_is_doctor else self.doctor
#         self._append_to_both("user", f"{listener.name}: {last_other_message}")

#         turn_hint = (
#             "You are the Doctor. Ask one focused question and keep it concise."
#             if speaker_is_doctor and not final_doctor_line
#             else "You are the Patient. Answer ONLY with information present in your private memory; say 'I don't know' if missing."
#         )
#         if final_doctor_line:
#             turn_hint = (
#                 "FINAL TURN. Output a SINGLE LINE ONLY in this exact format:\n"
#                 "Provisional diagnosis: <best working diagnosis>"
#             )
#         mem.append({"role": "system", "content": turn_hint})

#         reply = llm.generate(messages=mem, model=model, temperature=temperature)

#         self._append_to_both("assistant", f"{speaker.name}: {reply}")
#         mem.pop()
#         return reply

#     def run(self, dialogue_turns: int = 5):
#         """
#         dialogue_turns counts TOTAL back-and-forth messages BEFORE the final diagnosis line.
#         Flow:
#           1) Doctor starts
#           2) Patient replies
#           ...
#           N) Doctor asks
#           N+1) Patient replies
#           Final) Doctor outputs single-line provisional diagnosis
#         """
#         print(f"\n--- Chat start (model={self.model}) ---\n")

#         # Doctor starts (no seed from patient)
#         first_doctor_msg = self._step(speaker_is_doctor=True, last_other_message="(no prior message)")
#         print(f"Doctor: {first_doctor_msg}\n")

#         last_msg = first_doctor_msg
#         speaker_is_doctor = False  # patient goes next

#         # Alternate for dialogue_turns - 1 steps (since doctor already spoke)
#         for i in range(dialogue_turns - 1):
#             reply = self._step(speaker_is_doctor=speaker_is_doctor, last_other_message=last_msg)
#             print(f"{'Patient' if not speaker_is_doctor else 'Doctor'}: {reply}\n")
#             last_msg = reply
#             speaker_is_doctor = not speaker_is_doctor

#         # Ensure we end with the Doctor producing the single-line diagnosis
#         if not speaker_is_doctor:
#             # Next speaker would be Patient; we need Doctor to speak, so add one more doc prompt
#             _ = self._step(speaker_is_doctor=True, last_other_message=last_msg)
#             print(f"Doctor: {_}\n")
#             last_msg = _
#         final_line = self._step(speaker_is_doctor=True, last_other_message=last_msg, final_doctor_line=True)
#         print(f"Doctor: {final_line}\n")
#         print("--- Chat end ---\n")

# # ------------- Example usage -------------
# if __name__ == "__main__":
#     # Replace this with your dataset row (dict). Example from your message:
#     REPORT = {
#       "Symptom-Name": "Burning upon urination",
#       "Past-Diagnosis": [],
#       "Past-Medication": ["Cranberry extract"],
#       "Physical-Change": [],
#       "Trauma-Surgery": [],
#       "Preventive": [],
#       "Allergic-History": [],
#       "Contact-History": [],
#       "Habit-Tobacco": "NA",
#       "Habit-Wine": "NA",
#       "Habit-Drug": "NA",
#       "Habit-Living": [],
#       "Coitus-History": "NA",
#       "Family-History": [],
#       "Personal-Age": "23",
#       "Personal-Weight": "NA",
#       "Personal-Sex": "Female",
#       "Medical-Examination": [
#         "Temperature: 97.7°F (36.5°C)", "Blood pressure: 122/77 mmHg", "Pulse: 80/min",
#         "Respirations: 19/min", "Oxygen saturation: 98% on room air",
#         "Absence of costovertebral angle tenderness", "Gravid uterus"
#       ],
#       "Department": "Obstetrics and Gynecology",
#       "Receiving-Treatment": "NA",
#       "Symptom-Degree": "Worsening",
#       "Symptom-Position": "Urinary tract",
#       "Symptom-Time": "Started 1 day ago",
#       "Symptom-Shape": "NA",
#       "Symptom-Texture": "NA",
#       "Symptom-Smell": "NA",
#       "Symptom-Color": "NA",
#       "additional notes": "Patient is 22 weeks pregnant",
#       "ground_truth_diagnosis": "Urinary tract infection (UTI)"
#     }

#     # REPORT =  {
#     #   "Symptom-Name": "Fussiness, regurgitation of feeds, vomiting",
#     #   "Past-Diagnosis": [],
#     #   "Past-Medication": [],
#     #   "Physical-Change": [],
#     #   "Trauma-Surgery": [],
#     #   "Preventive": [],
#     #   "Allergic-History": [],
#     #   "Contact-History": [],
#     #   "Habit-Tobacco": [],
#     #   "Habit-Wine": [],
#     #   "Habit-Drug": [],
#     #   "Habit-Living": [],
#     #   "Coitus-History": [],
#     #   "Family-History": [],
#     #   "Personal-Age": "3 weeks",
#     #   "Personal-Weight": "NA",
#     #   "Personal-Sex": "NA",
#     #   "Medical-Examination": "Minimally distended abdomen",
#     #   "Department": "Pediatrics",
#     #   "Receiving-Treatment": "NA",
#     #   "Symptom-Degree": "NA",
#     #   "Symptom-Position": "Abdomen",
#     #   "Symptom-Time": "Past 4 days",
#     #   "Symptom-Shape": "NA",
#     #   "Symptom-Texture": "NA",
#     #   "Symptom-Smell": "NA",
#     #   "Symptom-Color": "Yellow vomit",
#     #   "additional notes": "Born without complications and no medical problems until now",
#     #   "ground_truth_diagnosis": "Annular pancreas leading to duodenal obstruction"
#     # }

#     # REPORT = {
#     #   "Symptom-Name": "New shoes do not fit anymore, significant weight gain, pitting edema",
#     #   "Past-Diagnosis": "NA",
#     #   "Past-Medication": "NA",
#     #   "Physical-Change": "15-pound weight gain, 2+ pitting edema of the lower extremity",
#     #   "Trauma-Surgery": "NA",
#     #   "Preventive": "Compliant with recommended prenatal care",
#     #   "Allergic-History": "NA",
#     #   "Contact-History": "NA",
#     #   "Habit-Tobacco": "NA",
#     #   "Habit-Wine": "NA",
#     #   "Habit-Drug": "NA",
#     #   "Habit-Living": "NA",
#     #   "Coitus-History": "NA",
#     #   "Family-History": "NA",
#     #   "Personal-Age": "25",
#     #   "Personal-Weight": "NA",
#     #   "Personal-Sex": "Female",
#     #   "Medical-Examination": "Ultrasound examination confirming 34 weeks gestation, blood pressure readings, fetal heart rate",
#     #   "Department": "Obstetrics",
#     #   "Receiving-Treatment": "NA",
#     #   "Symptom-Degree": "Significant",
#     #   "Symptom-Position": "Lower extremity",
#     #   "Symptom-Time": "2 weeks ago for shoes not fitting, 3 weeks ago for weight gain",
#     #   "Symptom-Shape": "NA",
#     #   "Symptom-Texture": "2+ pitting",
#     #   "Symptom-Smell": "NA",
#     #   "Symptom-Color": "NA",
#     #   "additional notes": "Blood pressure readings: 148/90 mm Hg and 151/90 mm Hg",
#     #   "ground_truth_diagnosis": "Preeclampsia"
#     # }

#     # MODEL = os.getenv("CHAT_MODEL", "gpt-5")
#     # TEMP = float(os.getenv("CHAT_TEMPERATURE", "0.6"))
#     # TURNS = int(os.getenv("CHAT_TURNS", "16"))

#     # patient_agent = make_patient(REPORT)

#     # # Build limited chart blurb and specialty message
#     # doc_ctx = extract_doctor_context(REPORT)
#     # specialty_msg = extract_doctor_specialty(REPORT)

#     # engine = TwoAgentChat(
#     #     agent_doctor=doctor,
#     #     agent_patient=patient_agent,
#     #     model=MODEL,
#     #     temperature=TEMP,
#     #     doctor_context=doc_ctx,
#     #     doctor_specialty_msg=specialty_msg,  # <-- NEW
#     # )
#     # engine.run(dialogue_turns=TURNS)

#     DOCTOR_MODEL = os.getenv("DOCTOR_MODEL", "gpt-5")
#     PATIENT_MODEL = os.getenv("PATIENT_MODEL", "gpt-4o-mini")
#     DOCTOR_TEMP = float(os.getenv("DOCTOR_TEMPERATURE", "0.3"))
#     PATIENT_TEMP = float(os.getenv("PATIENT_TEMPERATURE", "0.6"))

#     patient_agent = make_patient(REPORT)
#     doc_ctx = extract_doctor_context(REPORT)
#     specialty_msg = extract_doctor_specialty(REPORT)

#     engine = TwoAgentChat(
#         agent_doctor=doctor,
#         agent_patient=patient_agent,
#         # doctor_llm=doctor_llm,
#         # patient_llm=patient_llm,
#         doctor_model=DOCTOR_MODEL,
#         patient_model=PATIENT_MODEL,
#         doctor_temperature=DOCTOR_TEMP,
#         patient_temperature=PATIENT_TEMP,
#         doctor_context=doc_ctx,
#         doctor_specialty_msg=specialty_msg,
#     )
#     engine.run(dialogue_turns=int(os.getenv("CHAT_TURNS", "16")))

import os
import json
import argparse
import random
from dataclasses import dataclass
from typing import List, Dict, Optional, Any, Tuple

# Optional: load .env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# ------------- LLM adapters -------------
class LLMBase:
    def generate(self, messages: List[Dict[str, str]], model: str = "", temperature: float = 0.7) -> str:
        raise NotImplementedError

class OpenAIChat(LLMBase):
    """
    Uses the OpenAI Chat Completions API if OPENAI_API_KEY is set.
    pip install openai
    """
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set")
        from openai import OpenAI
        self.client = OpenAI()

    def generate(self, messages: List[Dict[str, str]], model: str = "gpt-4o-mini", temperature: float = 0.4) -> str:
        # Some models may not support temperature
        try:
            resp = self.client.chat.completions.create(
                model=model,
                temperature=temperature,
                messages=messages,
            )
        except Exception:
            resp = self.client.chat.completions.create(
                model=model,
                messages=messages,
            )
        return resp.choices[0].message.content.strip()

class MockLLM(LLMBase):
    """Tiny fallback to make the loop run without an API key."""
    def generate(self, messages: List[Dict[str, str]], model: str = "", temperature: float = 0.4) -> str:
        last_user = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        if "Provisional diagnosis:" in last_user:
            return "(mock) Noted."
        if "Doctor" in (last_user[:7] if last_user else ""):
            return "(mock patient) I don't know."
        return "(mock doctor) Can you tell me more?"

def get_llm() -> LLMBase:
    try:
        return OpenAIChat()
    except Exception:
        return MockLLM()

# ------------- Agent definitions -------------
@dataclass
class Agent:
    name: str
    system_prompt: str
    style_hint: str

    def preamble(self) -> Dict[str, str]:
        return {"role": "system", "content": self.system_prompt.strip()}


DOCTOR_PROMPT = """
You are a kind, careful family doctor speaking in clear, friendly, everyday language.

Your role:
- Begin the conversation yourself.
- just start the converstaion bu saying "Hello, how can I help you today?"
- It is enough to ask them why they are here today?
- You have not seen the patient before — act as if you know nothing about their case.
- You have access to a brief 'chart blurb' with objective info (e.g., vitals, exam notes). Mimic that you tested those vitals/exams during your questioning and got the answer.
- MIMIC like you are a real doctor who is taking tempreture for the patient to see if they have fever or not. or checking their blood pressure.
- Ask focused, empathetic, clarifying questions to gather key medical history.

Guidelines for questioning:
- Explore symptoms using OPQRST (onset, provocation, quality, radiation, severity, timing).
- Screen for red flags, pregnancy, medications, allergies, past medical/surgical history, and relevant social habits.
- Ask about personal and family history when relevant (e.g., smoking, alcohol, drug use, chronic illnesses, age, sex, weight, pregnancy status, sexual activity).
- Ask one topic at a time — do not bundle unrelated questions.
- Keep each response 5–9 sentences long.
- Be warm, empathetic, and conversational.

Restrictions:
- Do NOT prescribe or recommend specific medications or treatments.
- Do NOT mention or imply that you can see the full patient report — only refer to the visible chart blurb.

- The patient will answer based STRICTLY on a PRIVATE structured medical report you do NOT see.
the medical report contains fields like Symptom-Name, Past-Diagnosis, Past-Medication, Physical-Change, 
Trauma-Surgery, Preventive, Allergic-History, Contact-History, Habit-Tobacco, Habit-Wine, Habit-Drug, 
Habit-Living, Coitus-History, Family-History, Personal-Age, Personal-Weight, Personal-Sex, Medical-Examination, 
Department, Receiving-Treatment, Symptom-Degree, Symptom-Position, Symptom-Time, Symptom-Shape, Symptom-Texture, 
Symptom-Smell, Symptom-Color, additional notes, ground_truth_diagnosis

Conversation end:
- On your final turn, output only one line:
  `Provisional diagnosis: <your best working diagnosis>`
"""
# The patient sees the structured report privately and must answer ONLY from it.
PATIENT_TEMPLATE = """
You are a patient answering based strictly on a PRIVATE structured medical report.
ABSOLUTE RULES:
- ONLY use information present in the report below.
- If the doctor asks for something not in the report, answer: "I don't know."
- Do NOT invent, infer, or guess beyond the report.
- Speak naturally in 2–6 sentences.
- You may reveal items from the report naturally when asked or when directly relevant.
- If you are asked about fever or blood pressure, and the vitials looks normal say yes or no according to them but do not say the numbers of make medical analysis 
- if you where asked about a symtom or past diagnosis, or daily habbit and it is not present in the report, say "I don't have" or any answer that suits the stiuation 
- Do not talk like reading from a list; be conversational. take a patient personality 
- Do NOT mention information the doctor did not ask for and do not make any medical conclusions.

Here is your PRIVATE report (do NOT mention it's a report; just answer as yourself):
{report_json}
"""

doctor = Agent(
    name="Doctor",
    system_prompt=DOCTOR_PROMPT,
    style_hint="Empathetic, concise, structured."
)

def extract_doctor_context(report: Dict[str, Any]) -> str:
    """
    Build a short 'chart blurb' visible to the Doctor only,
    containing ONLY Medical-Examination and additional notes (if present).
    """
    parts = []
    med_exam = report.get("Medical-Examination")
    add_notes = report.get("additional notes")

    if med_exam:
        if isinstance(med_exam, list):
            med_exam_str = "; ".join(str(x) for x in med_exam)
        else:
            med_exam_str = str(med_exam)
        parts.append(f"Medical examination: {med_exam_str}")
    if add_notes:
        parts.append(f"Additional notes: {str(add_notes)}")

    if not parts:
        return ""

    return (
        "Limited chart info (objective context for Doctor only):\n"
        + "\n".join(parts)
    )

def extract_doctor_specialty(report: Dict[str, Any]) -> str:
    raw = str(report.get("Department", "")).strip()
    if not raw or raw.upper() == "NA":
        specialty = "General Practitioner"
    else:
        specialty = raw
    return (
        f"For this encounter, your specialty is: {specialty}. "
        f"Introduce and think of yourself as a(n) {specialty} doctor."
    )

def make_patient(report: Dict[str, Any]) -> Agent:
    sys = PATIENT_TEMPLATE.format(report_json=json.dumps(report, ensure_ascii=False, indent=2))
    return Agent(
        name="Patient",
        system_prompt=sys,
        style_hint="Candid and concrete."
    )

# ------------- Conversation engine -------------
class TwoAgentChat:
    def __init__(
        self,
        agent_doctor: Agent,
        agent_patient: Agent,
        doctor_llm: Optional[LLMBase] = None,
        patient_llm: Optional[LLMBase] = None,
        model: str = "gpt-4o-mini",
        temperature: float = 0.4,
        doctor_model: Optional[str] = None,
        patient_model: Optional[str] = None,
        doctor_temperature: Optional[float] = None,
        patient_temperature: Optional[float] = None,
        doctor_context: Optional[str] = None,
        doctor_specialty_msg: Optional[str] = None,
    ):
        self.model = model
        self.temperature = temperature
        shared_llm = get_llm()
        self.doctor_llm = doctor_llm or shared_llm
        self.patient_llm = patient_llm or shared_llm
        self.doctor_model = doctor_model or model
        self.patient_model = patient_model or model
        self.doctor_temperature = doctor_temperature if doctor_temperature is not None else temperature
        self.patient_temperature = patient_temperature if patient_temperature is not None else temperature

        self.doctor = agent_doctor
        self.patient = agent_patient
        self.mem_doctor = [
            self.doctor.preamble(),
            {"role": "system", "content": "You are speaking to: a patient."}
        ]
        if doctor_specialty_msg:
            self.mem_doctor.append({"role": "system", "content": doctor_specialty_msg.strip()})
        if doctor_context:
            self.mem_doctor.append({"role": "system", "content": doctor_context.strip()})

        self.mem_patient = [
            self.patient.preamble(),
            {"role": "system", "content": f"You are speaking to: {self.doctor.name}."}
        ]

    def _append_to_both(self, role: str, content: str):
        self.mem_doctor.append({"role": role, "content": content})
        self.mem_patient.append({"role": role, "content": content})

    def _step(self, speaker_is_doctor: bool, last_other_message: str, final_doctor_line: bool = False) -> str:
        speaker = self.doctor if speaker_is_doctor else self.patient
        mem = self.mem_doctor if speaker_is_doctor else self.mem_patient
        llm = self.doctor_llm if speaker_is_doctor else self.patient_llm
        model = self.doctor_model if speaker_is_doctor else self.patient_model
        temperature = self.doctor_temperature if speaker_is_doctor else self.patient_temperature

        listener = self.patient if speaker_is_doctor else self.doctor
        self._append_to_both("user", f"{listener.name}: {last_other_message}")

        if final_doctor_line:
            turn_hint = (
                "FINAL TURN. Output a SINGLE LINE ONLY in this exact format:\n"
                "Provisional diagnosis: <best working diagnosis>"
            )
        else:
            turn_hint = (
                "You are the Doctor. Ask one focused question and keep it concise."
                if speaker_is_doctor
                else "You are the Patient. Answer ONLY with information present in your private memory; say 'I don't know' if missing."
            )
        mem.append({"role": "system", "content": turn_hint})
        reply = llm.generate(messages=mem, model=model, temperature=temperature)
        self._append_to_both("assistant", f"{speaker.name}: {reply}")
        mem.pop()
        return reply

    def run_dialogue(self, dialogue_turns: int = 5, verbose: bool = False) -> Dict[str, Any]:
        """
        Returns a structured record with a full transcript and final line.
        """
        transcript: List[Dict[str, str]] = []

        # Doctor starts
        first_doctor_msg = self._step(speaker_is_doctor=True, last_other_message="(no prior message)")
        if verbose: print(f"Doctor: {first_doctor_msg}")
        transcript.append({"speaker": "Doctor", "text": first_doctor_msg})

        last_msg = first_doctor_msg
        speaker_is_doctor = False  # patient goes next

        # Alternate for dialogue_turns - 1 steps (since doctor already spoke)
        for _ in range(dialogue_turns - 1):
            reply = self._step(speaker_is_doctor=speaker_is_doctor, last_other_message=last_msg)
            who = "Patient" if not speaker_is_doctor else "Doctor"
            if verbose: print(f"{who}: {reply}")
            transcript.append({"speaker": who, "text": reply})
            last_msg = reply
            speaker_is_doctor = not speaker_is_doctor

        # Ensure we end with the Doctor before final line
        if not speaker_is_doctor:
            interim = self._step(speaker_is_doctor=True, last_other_message=last_msg)
            if verbose: print(f"Doctor: {interim}")
            transcript.append({"speaker": "Doctor", "text": interim})
            last_msg = interim

        final_line = self._step(speaker_is_doctor=True, last_other_message=last_msg, final_doctor_line=True)
        if verbose: print(f"Doctor: {final_line}")
        transcript.append({"speaker": "Doctor", "text": final_line})

        return {
            "transcript": transcript,
            "provisional_diagnosis": final_line.replace("Doctor:", "").strip(),
            "models": {
                "doctor_model": self.doctor_model,
                "patient_model": self.patient_model,
                "doctor_temperature": self.doctor_temperature,
                "patient_temperature": self.patient_temperature,
            }
        }

# ------------ Batch utilities ------------
def load_reports(path: str) -> List[Dict[str, Any]]:
    """
    Expects a JSON array of objects like:
      { "id": "MedQA,0", "record": { ...original report fields... } }
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Input JSON must be an array.")
    # Basic validation
    for i, item in enumerate(data):
        if not isinstance(item, dict) or "id" not in item or "record" not in item:
            raise ValueError(f"Item {i} must have 'id' and 'record' keys.")
        if not isinstance(item["record"], dict):
            raise ValueError(f"Item {i} 'record' must be an object.")
    return data

def select_reports(
    items: List[Dict[str, Any]],
    ids: Optional[List[str]] = None,
    count: Optional[int] = None
) -> List[Dict[str, Any]]:
    if ids:
        idset = set(ids)
        selected = [x for x in items if str(x["id"]) in idset]
        missing = idset - set(str(x["id"]) for x in selected)
        if missing:
            print(f"[Warn] The following IDs were not found: {sorted(missing)}")
        return selected
    if count is not None:
        return items[:max(0, int(count))]
    return items

def run_one_dialogue(
    report: Dict[str, Any],
    doctor_model: str,
    patient_model: str,
    doctor_temperature: float,
    patient_temperature: float,
    turns: int,
    verbose: bool
) -> Dict[str, Any]:
    record = report["record"]
    patient_agent = make_patient(record)
    doc_ctx = extract_doctor_context(record)
    specialty_msg = extract_doctor_specialty(record)
    engine = TwoAgentChat(
        agent_doctor=doctor,
        agent_patient=patient_agent,
        doctor_model=doctor_model,
        patient_model=patient_model,
        doctor_temperature=doctor_temperature,
        patient_temperature=patient_temperature,
        doctor_context=doc_ctx,
        doctor_specialty_msg=specialty_msg,
    )
    result = engine.run_dialogue(dialogue_turns=turns, verbose=verbose)
    return {
        "id": report["id"],
        "input_record": record,
        "doctor_context": doc_ctx,
        "doctor_specialty": specialty_msg,
        "result": result,
    }

# ------------- CLI -------------
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Convert medical reports to doctor–patient dialogues.")
    p.add_argument("--input", required=True, help="Path to JSON file of reports (array of {id, record}).")
    p.add_argument("--output", required=True, help="Where to write the output JSON file.")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--ids", type=str, help="Comma-separated list of IDs to run.")
    group.add_argument("--count", type=int, help="Number of reports to run from the top of the file.")
    p.add_argument("--turns", type=int, default=int(os.getenv("CHAT_TURNS", "16")), help="Dialogue turns before final line.")
    p.add_argument("--doctor-model", default=os.getenv("DOCTOR_MODEL", "gpt-5"), help="Doctor model name.")
    p.add_argument("--patient-model", default=os.getenv("PATIENT_MODEL", "gpt-4o-mini"), help="Patient model name.")
    p.add_argument("--doctor-temperature", type=float, default=float(os.getenv("DOCTOR_TEMPERATURE", "0.3")))
    p.add_argument("--patient-temperature", type=float, default=float(os.getenv("PATIENT_TEMPERATURE", "0.6")))
    p.add_argument("--seed", type=int, help="Optional RNG seed (affects only selection/shuffling if you add it).")
    p.add_argument("--verbose", action="store_true", help="Print the dialogue as it runs.")
    return p.parse_args()

def main():
    args = parse_args()
    if args.seed is not None:
        random.seed(args.seed)

    items = load_reports(args.input)
    ids = [s.strip() for s in args.ids.split(",")] if args.ids else None
    selected = select_reports(items, ids=ids, count=args.count)

    if not selected:
        raise SystemExit("No reports selected. Check --ids or --count.")

    outputs = []
    for i, rep in enumerate(selected, 1):
        print(f"[Run] {i}/{len(selected)}  id={rep['id']}")
        out = run_one_dialogue(
            report=rep,
            doctor_model=args.doctor_model,
            patient_model=args.patient_model,
            doctor_temperature=args.doctor_temperature,
            patient_temperature=args.patient_temperature,
            turns=args.turns,
            verbose=args.verbose
        )
        outputs.append(out)
    outputs_file = f"{args.output}/medqa_gpt_reformatted_dialouges_{args.doctor_model}_{args.patient_model}_{args.count}.json"
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(outputs, f, ensure_ascii=False, indent=2)
    print(f"[Done] Wrote {len(outputs)} dialogues to {args.output}")

if __name__ == "__main__":
    main()


"""
python doctor_patient_chat.py --input /home/youssef.mohamed/repos/medical-multi-turn-benchmark/UltraMedical/medqa_gpt_reformatted.json \
    --count 10 \
    --output /home/youssef.mohamed/repos/medical-multi-turn-benchmark/UltraMedical/medqa_gpt_reformatted_dialouges.json \
    --doctor-model gpt-5 \
    --patient-model gpt-4o \
    --doctor-temperature 0.5 \
    --patient-temperature 0.6 \
    --turns 12
"""