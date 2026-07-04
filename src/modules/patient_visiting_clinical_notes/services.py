from src.models import PatientVisitingClinicalNoteModel
from src.modules import ModuleBase
from src.modules.patient_visiting_clinical_notes.inputs import ClinicalNoteInput


class PatientVisitingClinicalNoteService(ModuleBase[PatientVisitingClinicalNoteModel, ClinicalNoteInput, ClinicalNoteInput]):
    pass


PatientVisitingClinicalNoteBase = PatientVisitingClinicalNoteService(PatientVisitingClinicalNoteModel)
