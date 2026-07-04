import strawberry

# --- Workflow/audit domain (formerly macs) ---
from src.modules.chain_of_approval_logs.api import ProcessLogsQuery
from src.modules.statuses.api import StatusMutation, StatusQuery
from src.modules.workflow_processes.api import WorkflowProcessMutation, WorkflowProcessQuery
from src.modules.workflows.api import WorkFlowQuery, WorkFlowMutation

# --- Identity/HR domain (formerly muas) ---
from src.modules.auth.api import AuthQuery, AuthMutation
from src.modules.campuses.api import CampusQuery, CampusMutation
from src.modules.colleges.api import CollegeMutation, CollegeQuery
from src.modules.countries.api import CountryQuery, CountryMutation
from src.modules.departments.api import DepartmentQuery, DepartmentMutation
from src.modules.marital_statuses.api import MaritalStatusQuery, MaritalStatusMutation
from src.modules.occupations.api import OccupationMutation, OccupationQuery
from src.modules.permissions.api import PermissionQuery, PermissionMutation
from src.modules.role_permissions.api import RolePermissionMutation, RolePermissionQuery
from src.modules.roles.api import RoleQuery, RoleMutation
from src.modules.salutations.api import SalutationQuery, SalutationMutation
from src.modules.staff_categories.api import StaffCategoryQuery, StaffCategoryMutation
from src.modules.lock_account.api import LockStaffAccountMutation, LockStaffAccountQuery
from src.modules.staff_terms.api import StaffTermQuery, StaffTermMutation
from src.modules.staffs.api import StaffQuery, StaffMutation
from src.modules.tribes.api import TribeQuery, TribeMutation
from src.modules.user_roles.api import UserRoleMutation, UserRoleQuery
from src.modules.users.api import UsersQuery, UserMutation

# --- Hospital-ops domain (formerly mhcs) ---
from src.modules.institutions.api import InstitutionMutation, InstitutionQuery
from src.modules.antinatal.api import AntinatalQuery, AntinatalMutation
from src.modules.area_of_residences.api import AreaOfResidenceMutation, AreaOfResidenceQuery
from src.modules.bulk_mails.api import BulkMailMutation, BulkMailQuery
from src.modules.campus_stores.api import CampusStoreQuery
from src.modules.child_growth_rates.api import ChildGrowthRateQuery, ChildGrowthRateMutation
from src.modules.child_growths.api import ChildGrowthMutation, ChildGrowthQuery
from src.modules.diseases.api import DiseaseQuery, DiseaseMutation
from src.modules.diseases_categories.api import DiseaseCategoryQuery, DiseaseCategoryMutation
from src.modules.dispensing_zone_stocks.api import DispensingZoneStockQuery
from src.modules.dispensing_zones.api import DispensingZoneMutation, DispensingZoneQuery
from src.modules.dosages.api import DosageMutation, DosageQuery
from src.modules.family_planing.api import FamilyPlaningQuery, FamilyPlaningMutation
from src.modules.family_planing_methodologies.api import FamilyPlaningMethodologyQuery, FamilyPlaningMethodologyMutation
from src.modules.insurance_medical_supplies.api import InsuranceMedicalSupplyQuery, InsuranceMedicalSupplyMutation
from src.modules.insurance_medicines.api import InsuranceMedicineMutation, InsuranceMedicineQuery
from src.modules.insurance_tests.api import InsuranceTestMutation, InsuranceTestQuery
from src.modules.insurances.api import InsuranceQuery, InsuranceMutation
from src.modules.inventories.api import InventoryQuery, InventoryMutation
from src.modules.inventory_adjustments.api import InventoryAdjustmentMutation, InventoryAdjustmentQuery
from src.modules.inventory_batch_list.api import InventoryBatchListMutation, InventoryBatchListQuery
from src.modules.inventory_batches.api import InventoryBatchMutation, InventoryBatchQuery
from src.modules.inventory_orders.api import InventoryOrderMutation, InventoryOrderQuery
from src.modules.inventory_records.api import InventoryRecordQuery, InventoryRecordMutation
from src.modules.invoices.api import InvoiceQuery
from src.modules.lab_test_deseases.api import LabTestDiseaseQuery, LabTestDiseaseMutation
from src.modules.lab_test_groups.api import LabTestGroupQuery, LabTestGroupMutation
from src.modules.lab_test_inventories.api import LabTestInventoryMutation, LabTestInventoryQuery
from src.modules.lab_test_inventory_with_same_usage.api import LabTestInventoryWithSameUsageQuery, \
    LabTestInventoryWithSameUsageMutation
from src.modules.lab_tests.api import LabTestMutation, LabTestQuery
from src.modules.measure_units.api import MeasureUnitQuery, MeasureUnitMutation
from src.modules.medical_supplies.api import MedicalSupplyQuery, MedicalSupplyMutation
from src.modules.medication_materials.api import MedicationMaterialQuery, MedicationMaterialMutation
from src.modules.patent_visiting_lab_tests.api import PatientVisitingLabTestMutation, PatientVisitingLabTestQuery
from src.modules.patent_visiting_medications.api import PatientVisitingMedicationMutation, \
    PatientVisitingMedicationQuery
from src.modules.patent_visiting_procedures.api import PatientVisitingProcedureQuery, PatientVisitingProcedureMutation
from src.modules.patient_file_movements.api import PatientFileMovementQuery, PatientFileMovementMutation
from src.modules.patient_visiting_clinical_notes.api import ClinicalNoteQuery, ClinicalNoteMutation
from src.modules.patient_visiting_diseases.api import PatientVisitingDiseaseQuery, PatientVisitingDiseaseMutation
from src.modules.patient_visiting_orders.api import PatientVisitingOrderQuery, PatientVisitingOrderMutation
from src.modules.patient_visiting_provisional_diagnosis.api import PatientVisitingProvisionalDiagnosisQuery, \
    PatientVisitingProvisionalDiagnosisMutation
from src.modules.patient_visiting_referrals.api import PatientVisitingReferralQuery, PatientVisitingReferralMutation
from src.modules.patient_visiting_services.api import PatientVisitingServiceMutation, PatientVisitingServiceQuery
from src.modules.patient_visiting_vital_signs.api import PatientVisitingVitalSignMutation, PatientVisitingVitalSignQuery
from src.modules.patient_visitings.api import PatientVisitingMutation, PatientVisitingQuery
from src.modules.patients.api import PatientQuery, PatientMutation
from src.modules.postinatal.api import PostnatalQuery, PostnatalMutation
from src.modules.receipt_reconciliations.api import ReceiptReconciliationMutation, ReceiptReconciliationQuery
from src.modules.receipts.api import ReceiptMutation, ReceiptQuery
from src.modules.referral_types.api import ReferralTypeMutation, ReferralTypeQuery
from src.modules.store_distributions.api import StoreDistributionQuery, StoreDistributionMutation
from src.modules.water_net.api import WaterNetQuery, WaterNetMutation
from src.modules.working_performances.api import WorkingPerformanceQuery


@strawberry.type
class QuerySchema(
    StatusQuery, WorkFlowQuery, WorkflowProcessQuery, ProcessLogsQuery,
    AuthQuery, UsersQuery, PermissionQuery, RoleQuery, CountryQuery, StaffQuery, StaffTermQuery,
    StaffCategoryQuery, RolePermissionQuery, UserRoleQuery, MaritalStatusQuery, SalutationQuery,
    CampusQuery, CollegeQuery, DepartmentQuery, OccupationQuery, TribeQuery, LockStaffAccountQuery,
    PatientQuery, MeasureUnitQuery, InventoryQuery, InventoryBatchQuery, StoreDistributionQuery,
    CampusStoreQuery, InsuranceQuery, InsuranceMedicineQuery, AreaOfResidenceQuery,
    PatientFileMovementQuery, DispensingZoneQuery, InventoryOrderQuery, PatientVisitingServiceQuery,
    InvoiceQuery, DispensingZoneStockQuery, PatientVisitingVitalSignQuery, ReceiptQuery, ClinicalNoteQuery,
    LabTestGroupQuery, LabTestQuery, InsuranceTestQuery, LabTestInventoryQuery, PatientVisitingMedicationQuery,
    PatientVisitingLabTestQuery, LabTestInventoryWithSameUsageQuery, DosageQuery, MedicationMaterialQuery,
    PatientVisitingQuery, DiseaseQuery, LabTestDiseaseQuery, PatientVisitingDiseaseQuery, ReceiptReconciliationQuery,
    BulkMailQuery, PatientVisitingOrderQuery, MedicalSupplyQuery, InsuranceMedicalSupplyQuery,
    PatientVisitingProcedureQuery, WorkingPerformanceQuery,
    PatientVisitingProvisionalDiagnosisQuery, InventoryRecordQuery, InventoryAdjustmentQuery, DiseaseCategoryQuery,
    FamilyPlaningMethodologyQuery, FamilyPlaningQuery,
    ReferralTypeQuery, PatientVisitingReferralQuery, PostnatalQuery, ChildGrowthRateQuery, ChildGrowthQuery,
    InventoryBatchListQuery, AntinatalQuery, WaterNetQuery, InstitutionQuery,
):
    pass


@strawberry.type
class MutationSchema(
    StatusMutation, WorkFlowMutation, WorkflowProcessMutation,
    PermissionMutation, RoleMutation, CountryMutation, StaffMutation, StaffTermMutation,
    StaffCategoryMutation, RolePermissionMutation, UserRoleMutation, UserMutation,
    MaritalStatusMutation, SalutationMutation, CampusMutation, CollegeMutation, DepartmentMutation,
    OccupationMutation, TribeMutation, AuthMutation, LockStaffAccountMutation,
    PatientMutation, MeasureUnitMutation, InventoryMutation, InventoryBatchMutation,
    StoreDistributionMutation, InsuranceMutation, InsuranceMedicineMutation, AreaOfResidenceMutation,
    DispensingZoneMutation, InventoryOrderMutation, PatientVisitingServiceMutation,
    PatientVisitingMutation, PatientVisitingVitalSignMutation, ReceiptMutation, ClinicalNoteMutation,
    LabTestGroupMutation, LabTestMutation, InsuranceTestMutation, LabTestInventoryMutation,
    PatientVisitingLabTestMutation, LabTestInventoryWithSameUsageMutation, DosageMutation,
    PatientVisitingMedicationMutation, MedicationMaterialMutation, ReceiptReconciliationMutation,
    DiseaseMutation, LabTestDiseaseMutation, BulkMailMutation, PatientVisitingDiseaseMutation,
    PatientVisitingOrderMutation, MedicalSupplyMutation,
    InsuranceMedicalSupplyMutation, PatientVisitingProcedureMutation, PatientFileMovementMutation,
    PatientVisitingProvisionalDiagnosisMutation,
    InventoryAdjustmentMutation, DiseaseCategoryMutation, FamilyPlaningMethodologyMutation, FamilyPlaningMutation,
    ReferralTypeMutation, PatientVisitingReferralMutation,
    PostnatalMutation, ChildGrowthRateMutation, ChildGrowthMutation, InventoryRecordMutation,
    InventoryBatchListMutation, AntinatalMutation, WaterNetMutation, InstitutionMutation,
):
    pass
