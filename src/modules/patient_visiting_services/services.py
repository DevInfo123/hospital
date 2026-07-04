from src.models.patient_visiting_services import PatientVisitingServiceModel
from src.modules import ModuleBase
from src.modules.patient_visiting_services.inputs import PatientVisitingServiceInput


class PatientVisitingServices(ModuleBase[PatientVisitingServiceModel, PatientVisitingServiceInput, PatientVisitingServiceInput]):
    pass


PatientVisitingServicesBase = PatientVisitingServices(PatientVisitingServiceModel)
