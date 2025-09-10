"""
Open Dental API Client

Handles HTTP requests to Open Dental FHIR API for production data extraction
"""

import requests
import time
from datetime import datetime, date
from typing import Dict, List, Optional, Union, Any
from config.settings import OPEN_DENTAL_CONFIG
from src.extractors.opendental.auth import OpenDentalAuth
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class OpenDentalAPIClient:
    """Client for Open Dental FHIR API operations"""
    
    def __init__(self, auth: Optional[OpenDentalAuth] = None):
        """Initialize API client with authentication"""
        self.auth = auth or OpenDentalAuth()
        self.base_url = OPEN_DENTAL_CONFIG["base_url"]
        self.timeout = OPEN_DENTAL_CONFIG["timeout"]
        self.rate_limit_delay = OPEN_DENTAL_CONFIG["rate_limit_delay"]
        
    def _make_request(self, endpoint: str, params: Optional[Dict] = None, method: str = "GET", json_body: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make authenticated request to Open Dental API
        
        Args:
            endpoint: API endpoint (e.g., 'patients', 'appointments', 'queries/ShortQuery')
            params: Query parameters (for GET requests)
            method: HTTP method ('GET', 'PUT', 'POST')
            json_body: JSON body for PUT/POST requests
            
        Returns:
            JSON response as dictionary
        """
        try:
            url = f"{self.base_url}/{endpoint}"
            headers = self.auth.get_auth_headers()
            
            logger.info(f"Making {method} request to Open Dental API: {endpoint}")
            
            if method.upper() == "GET":
                response = requests.get(
                    url=url,
                    headers=headers,
                    params=params or {},
                    timeout=self.timeout
                )
            elif method.upper() == "PUT":
                response = requests.put(
                    url=url,
                    headers=headers,
                    params=params or {},
                    json=json_body,
                    timeout=self.timeout
                )
            elif method.upper() == "POST":
                response = requests.post(
                    url=url,
                    headers=headers,
                    params=params or {},
                    json=json_body,
                    timeout=self.timeout
                )
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            if response.status_code in [200, 201]:
                data = response.json()
                logger.info(f"Successfully retrieved data from {endpoint}: {len(data) if isinstance(data, list) else 1} records")
                return data
            else:
                logger.error(f"API request failed: {response.status_code} - {response.text}")
                response.raise_for_status()
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request to {endpoint} failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in API request: {e}")
            raise
    
    def get_appointments(self, date_str: str) -> List[Dict]:
        """
        Get appointments for a specific date
        
        Args:
            date_str: Date in YYYY-MM-DD format
            
        Returns:
            List of appointment records
        """
        try:
            logger.info(f"Fetching appointments for date: {date_str}")
            
            # Convert date to parameters that Open Dental might expect
            params = {
                "date": date_str,
                "_count": 1000  # Request up to 1000 records
            }
            
            appointments = self._make_request("appointments", params)
            
            # Add rate limiting
            time.sleep(self.rate_limit_delay)
            
            return appointments if isinstance(appointments, list) else [appointments]
            
        except Exception as e:
            logger.error(f"Failed to fetch appointments: {e}")
            return []
    
    def get_procedurelogs(self, patient_nums: List[int] = None) -> List[Dict]:
        """
        Get procedure logs (production data) for patients
        
        Args:
            patient_nums: List of PatNum values to get procedures for
            
        Returns:
            List of procedure log records with production data
        """
        try:
            logger.info("Fetching procedure logs for production data")
            
            all_procedures = []
            
            # If specific patients provided, get their procedures
            if patient_nums:
                for pat_num in patient_nums[:10]:  # Limit to avoid too many requests
                    try:
                        params = {"PatNum": pat_num}
                        procedures = self._make_request("procedurelogs", params)
                        
                        if isinstance(procedures, list):
                            all_procedures.extend(procedures)
                        elif procedures:
                            all_procedures.append(procedures)
                            
                        time.sleep(self.rate_limit_delay)
                        
                    except Exception as e:
                        logger.warning(f"Failed to get procedures for patient {pat_num}: {e}")
                        continue
            else:
                # Use queries to get recent procedures across all patients
                # This will be implemented if needed
                logger.info("Getting procedures via queries endpoint would be more efficient for all patients")
                
            logger.info(f"Retrieved {len(all_procedures)} procedure records")
            return all_procedures
            
        except Exception as e:
            logger.error(f"Failed to fetch procedure logs: {e}")
            return []
    
    def get_recent_patients(self, limit: int = 50) -> List[Dict]:
        """
        Get recent patients to find who has recent procedures
        
        Args:
            limit: Maximum number of patients to return
            
        Returns:
            List of patient records
        """
        try:
            logger.info(f"Fetching recent patients (limit: {limit})")
            
            params = {"Limit": limit}
            patients = self._make_request("patients", params)
            
            time.sleep(self.rate_limit_delay)
            
            return patients if isinstance(patients, list) else [patients]
            
        except Exception as e:
            logger.error(f"Failed to fetch patients: {e}")
            return []
    
    def get_providers(self) -> List[Dict]:
        """
        Get list of providers (doctors and hygienists)
        
        Returns:
            List of provider records
        """
        try:
            logger.info("Fetching providers list")
            
            # Use correct endpoint from API spec
            providers = self._make_request("providers")
            
            time.sleep(self.rate_limit_delay)
            
            return providers if isinstance(providers, list) else [providers]
            
        except Exception as e:
            logger.error(f"Failed to fetch providers: {e}")
            return []
    
    def get_all_procedurelogs(self) -> List[Dict]:
        """
        Get all procedure logs from the /procedurelogs API endpoint
        
        Returns:
            List of all procedure logs
        """
        try:
            logger.info("Getting all procedure logs from /procedurelogs API")
            
            # Call the procedurelogs endpoint directly
            procedurelogs = self._make_request("procedurelogs")
            
            time.sleep(self.rate_limit_delay)
            
            if isinstance(procedurelogs, list):
                logger.info(f"Retrieved {len(procedurelogs)} total procedure logs")
                return procedurelogs
            else:
                logger.warning("Procedurelogs API returned non-list result")
                return []
            
        except Exception as e:
            logger.error(f"Failed to get procedure logs: {e}")
            return []

    def run_new_patients_query(self, from_date: str, to_date: str, clinic: str = "camarillo") -> List[Dict]:
        """
        Run the new patients query with referral source, production diagnosed on first visit and total of payments
        
        Args:
            from_date: Start date in YYYY-MM-DD format
            to_date: End date in YYYY-MM-DD format  
            clinic: Clinic abbreviation to filter by
            
        Returns:
            List of new patient records with comprehensive data
        """
        try:
            logger.info(f"Running new patients query from {from_date} to {to_date} for clinic: {clinic}")
            
            # The new patients SQL query exactly as provided by user
            sql_query = f"""
/*MODIFIED 187 New Patients with referral source, production diagnosed on first visit and total of payments for that day.*/
/*For Versions 17.1 and greater. Please update your version accordingly.*/

/*Change dates between the ' ' in format 'YYYY-mm-dd'*/
SET @FromDate='{from_date}' , @ToDate='{to_date}';
/* Enter clinic abbreviations between the '' below, separated by comma. Enter 'Unassigned' for patients not assigned to a clinic. Leave blank to run for all clinics, including 'Unassigned'. */
SET @Clinics='{clinic}';

/*---------------------DO NOT MODIFY BELOW THIS LINE---------------------*/
/*Query code written/modified: 05/06/2009, 04/04/2018, 07/27/2023:MattG, 06/19/2024:TylerT*/

SELECT 
	p.DateFirstVisit
	, p.PatNum
	, COALESCE(clin.Abbr, 'Unassigned') AS 'Clinic'
	, COALESCE(SUBSTRING_INDEX(GROUP_CONCAT(r.LName ORDER BY ra.RefDate ASC SEPARATOR '^|^'), '^|^', 1), '') AS 'RefLName' 
	, COALESCE(SUBSTRING_INDEX(GROUP_CONCAT(r.FName ORDER BY ra.RefDate ASC SEPARATOR '^|^'), '^|^', 1), '') AS 'RefFName'
	, FORMAT((
		/* Get the sum of procedure fees for procedures treatment planned on each patient's first visit. */
		SELECT
			SUM(pl.ProcFee * (pl.BaseUnits + pl.UnitQty))
		FROM procedurelog pl
		WHERE pl.PatNum = p.PatNum
			AND pl.DateTP = p.DateFirstVisit
			AND pl.ProcStatus != 6 -- Deleted
	), 2) AS '$Diagnosed'
	, FORMAT(COALESCE((
		/* Get the sum of patient payments made on each patient's first visit. */
		SELECT
			SUM(ps.SplitAmt)
		FROM paysplit ps 	
		WHERE ps.DatePay = p.DateFirstVisit
			AND ps.PatNum = p.PatNum
	), 0), 2) AS '$FirstVisitPay'
	, FORMAT(COALESCE((
		/* Get the sum of procedure fees attached to scheduled appointments for each patient. */
		SELECT
			SUM(pl.ProcFee * (pl.BaseUnits + pl.UnitQty))
		FROM procedurelog pl
		INNER JOIN appointment apt
			ON apt.AptNum = pl.AptNum
			AND apt.AptDateTime > CURDATE()
			AND apt.AptStatus = 1 /* Scheduled */
		WHERE pl.PatNum = p.PatNum
	), 0), 2) AS '$Scheduled'
	, p.Gender
	, p.Position
	, TIMESTAMPDIFF(YEAR, p.Birthdate, CURDATE()) AS 'Age'
	, p.Zip
FROM patient p
LEFT JOIN refattach ra
	ON ra.PatNum = p.PatNum 
	AND ra.RefType = 1 /* RefFrom */ 
LEFT JOIN referral r
	ON r.ReferralNum = ra.ReferralNum 
LEFT JOIN clinic clin
	ON clin.ClinicNum = p.ClinicNum
WHERE p.PatStatus = 0 /* Patient */
	AND p.DateFirstVisit BETWEEN DATE(@FromDate) AND DATE(@ToDate)
	AND IF(LENGTH(@Clinics) = 0, TRUE, FIND_IN_SET(COALESCE(clin.Abbr, 'Unassigned'), @Clinics)) /* Clinic filter */
GROUP BY p.PatNum
ORDER BY p.DateFirstVisit, p.LName, p.FName
"""
            
            # Use ShortQuery endpoint for direct results
            request_body = {"SqlCommand": sql_query}
            
            logger.info("Making request to queries/ShortQuery endpoint for new patients")
            query_results = self._make_request("queries/ShortQuery", method="PUT", json_body=request_body)
            
            time.sleep(self.rate_limit_delay)
            
            if isinstance(query_results, list):
                logger.info(f"New patients query returned {len(query_results)} records")
                return query_results
            else:
                logger.warning("New patients query returned non-list result")
                return []
            
        except Exception as e:
            logger.error(f"Failed to run new patients query: {e}")
            return []

    def get_production_data(self, target_date: Union[str, date]) -> Dict[str, Any]:
        """
        Get comprehensive financial data using corrected SQL queries (matching get_final_corrected_data_2025_09_02.py logic)
        
        Args:
            target_date: Date as string (YYYY-MM-DD) or date object
            
        Returns:
            Dictionary with production, adjustments, write-offs, and income data
        """
        try:
            # Convert date to string format
            if isinstance(target_date, date):
                date_str = target_date.strftime("%Y-%m-%d")
            else:
                date_str = str(target_date)
                
            logger.info(f"Getting comprehensive financial data for {date_str}")
            
            production_data = {
                "target_date": date_str,
                "extraction_timestamp": datetime.now().isoformat()
            }
            
            # Get providers (for doctor/hygienist identification)
            logger.info("Fetching providers...")
            production_data["providers"] = self.get_providers()
            
            # Get production data with provider breakdown (individual doctors/hygienists)
            logger.info("Fetching production data with provider breakdown...")
            production_query = f"""
            SELECT
                clinic.Description AS 'Clinic',
                prov.FName,
                prov.LName,
                prov.Abbr,
                prov.IsSecondary,
                SUM(pl.ProcFee * (pl.BaseUnits + pl.UnitQty)) AS 'Production'
            FROM procedurelog pl
            INNER JOIN patient p ON pl.PatNum = p.PatNum
            LEFT JOIN clinic clinic ON pl.ClinicNum = clinic.ClinicNum
            LEFT JOIN provider prov ON pl.ProvNum = prov.ProvNum
            WHERE pl.ProcDate = '{date_str}'
                AND pl.ProcStatus = 2
                AND pl.ProcFee > 0
            GROUP BY clinic.ClinicNum, clinic.Description, prov.ProvNum, prov.FName, prov.LName, prov.Abbr, prov.IsSecondary
            ORDER BY Production DESC;
            """
            
            production_request = {"SqlCommand": production_query}
            production_data["production_procedures"] = self._make_request("queries/ShortQuery", method="PUT", json_body=production_request)
            
            # Get write-offs separately using batching approach to get ALL records
            logger.info("Fetching write-offs data with batching...")
            production_data["writeoffs"] = self._get_all_writeoffs_batch(date_str)
            
            # Get patient payments received ON the date (by clinic) - EXACT working aggregation
            logger.info("Fetching patient payments...")
            patient_payments_query = f"""
            SELECT
                clinic.Description AS 'Clinic',
                SUM(ps.SplitAmt) AS 'PatientIncome'
            FROM paysplit ps
            INNER JOIN patient p ON ps.PatNum = p.PatNum
            LEFT JOIN clinic clinic ON p.ClinicNum = clinic.ClinicNum
            WHERE ps.DatePay = '{date_str}'
            GROUP BY clinic.ClinicNum, clinic.Description;
            """
            
            patient_request = {"SqlCommand": patient_payments_query}
            production_data["patient_payments"] = self._make_request("queries/ShortQuery", method="PUT", json_body=patient_request)
            
            # Get insurance payments received ON the date (by clinic) - EXACT working aggregation
            logger.info("Fetching insurance payments...")
            insurance_payments_query = f"""
            SELECT
                clinic.Description AS 'Clinic',
                SUM(cp.InsPayAmt) AS 'InsuranceIncome'
            FROM claimproc cp
            INNER JOIN patient p ON cp.PatNum = p.PatNum
            LEFT JOIN clinic clinic ON p.ClinicNum = clinic.ClinicNum
            WHERE cp.DateCP = '{date_str}'
                AND cp.InsPayAmt > 0
            GROUP BY clinic.ClinicNum, clinic.Description;
            """
            
            insurance_request = {"SqlCommand": insurance_payments_query}
            production_data["insurance_payments"] = self._make_request("queries/ShortQuery", method="PUT", json_body=insurance_request)
            
            # Get adjustments by clinic - EXACT working aggregation
            logger.info("Fetching adjustments...")
            adjustments_query = f"""
            SELECT
                clinic.Description AS 'Clinic',
                SUM(adj.AdjAmt) AS 'Adjustments'
            FROM adjustment adj
            INNER JOIN patient p ON adj.PatNum = p.PatNum
            LEFT JOIN clinic clinic ON p.ClinicNum = clinic.ClinicNum
            WHERE adj.AdjDate = '{date_str}'
            GROUP BY clinic.ClinicNum, clinic.Description;
            """
            
            adjustments_request = {"SqlCommand": adjustments_query}
            production_data["adjustments"] = self._make_request("queries/ShortQuery", method="PUT", json_body=adjustments_request)
            
            logger.info(f"Financial data retrieved: {len(production_data.get('providers', []))} providers, "
                       f"{len(production_data.get('production_procedures', []))} procedures, "
                       f"{len(production_data.get('writeoffs', []))} write-offs, "
                       f"{len(production_data.get('patient_payments', []))} patient payments, "
                       f"{len(production_data.get('insurance_payments', []))} insurance payments, "
                       f"{len(production_data.get('adjustments', []))} adjustments")
            
            return production_data
            
        except Exception as e:
            logger.error(f"Failed to get production data: {e}")
            raise

    def _get_all_writeoffs_batch(self, date_str: str) -> List[Dict]:
        """
        Get ALL write-offs using batching approach to overcome 100-record limit
        
        Args:
            date_str: Date string in YYYY-MM-DD format
            
        Returns:
            List of all write-off records
        """
        try:
            all_writeoffs = []
            offset = 0
            batch_size = 100
            
            while True:
                logger.info(f"Fetching write-offs batch at offset {offset}...")
                
                # Batch query with OFFSET to get all records
                writeoff_query = f"""
                SELECT
                    clinic.Description AS 'Clinic',
                    cp.WriteOff,
                    cp.ProcNum,
                    cp.ClaimProcNum
                FROM claimproc cp
                INNER JOIN patient p ON cp.PatNum = p.PatNum
                LEFT JOIN clinic clinic ON p.ClinicNum = clinic.ClinicNum
                LEFT JOIN procedurelog pl ON cp.ProcNum = pl.ProcNum
                WHERE pl.ProcDate = '{date_str}'
                    AND cp.WriteOff > 0
                ORDER BY cp.ClaimProcNum
                LIMIT {batch_size} OFFSET {offset};
                """
                
                writeoff_request = {"SqlCommand": writeoff_query}
                batch_result = self._make_request("queries/ShortQuery", method="PUT", json_body=writeoff_request)
                
                if not batch_result or len(batch_result) == 0:
                    logger.info(f"No more write-off records found at offset {offset}")
                    break
                    
                logger.info(f"Got {len(batch_result)} write-off records in this batch")
                all_writeoffs.extend(batch_result)
                
                # If we got less than batch_size, we've reached the end
                if len(batch_result) < batch_size:
                    logger.info(f"Last write-off batch - got {len(batch_result)} records")
                    break
                    
                offset += batch_size
                
                # Add rate limiting between batches
                time.sleep(self.rate_limit_delay)
            
            logger.info(f"Retrieved {len(all_writeoffs)} total write-off records")
            return all_writeoffs
            
        except Exception as e:
            logger.error(f"Failed to get write-offs with batching: {e}")
            return []

    def get_recall_retention_data(self, from_date: str, to_date: str, recall_codes: str = "D1110,D4910,D4341,D1120", clinics: str = "") -> Dict[str, any]:
        """
        Get recall retention rate data using the Marketing - Retention Rate query with batching
        
        Args:
            from_date: Start date in YYYY-MM-DD format
            to_date: End date in YYYY-MM-DD format  
            recall_codes: Comma-separated procedure codes (default: D1110,D4910,D4341,D1120)
            clinics: Comma-separated clinic abbreviations (empty for all clinics)
            
        Returns:
            Dict containing recall retention data and counts
        """
        try:
            logger.info(f"Getting recall retention data from {from_date} to {to_date} with batching")
            
            all_recall_records = []
            offset = 0
            batch_size = 100
            
            while True:
                logger.info(f"Fetching recall retention batch at offset {offset}...")
                
                # The Marketing - Retention Rate SQL query with LIMIT/OFFSET for batching
                recall_query = f"""
/*QR54780 Patients seen in a specified date range with phone numbers and recall appointment dates for appointments with the specified procedures attached.*/

/*Enter dates between the '' below in YYYY-MM-DD format*/
SET @FromDate='{from_date}', @ToDate='{to_date}';
/*Enter a comma-separated list of procedures codes between the '' below. Leave blank to run for all.*/
SET @RecallCodes='{recall_codes}'; 
/*Enter a comma-separated list of clinic abbreviations between the '' below. Enter unassigned for patients with no assigned clinic. Leave blank to run for all, including unassigned.*/
SET @Clinics='{clinics}';

/*------------------- DO NOT MODIFY BELOW THIS LINE  -------------------*/
/*Query code written/modified: 06/25/2024:WillHa*/ 

SELECT
	p.PatNum
	,p.WirelessPhone
	,p.HmPhone
	,IFNULL((
		-- Most recent complete appointment with the specified recall codes attached for each patient
		SELECT
			MAX(a2.AptDateTime)
		FROM appointment a2
		INNER JOIN procedurelog pl
			ON pl.AptNum = a2.AptNum
		INNER JOIN procedurecode pc
			ON pc.CodeNum = pl.CodeNum
			AND IF(LENGTH(@RecallCodes) = 0, TRUE, FIND_IN_SET(pc.ProcCode, @RecallCodes)) -- Code filter
		WHERE a2.PatNum = p.PatNum
			AND a2.AptStatus = 2 -- Complete
	), '') AS 'LastRecallAppt'
	,IFNULL((
		-- Next scheduled appointment with the specified recall procedures attached as of the date the report is ran for each patient
		SELECT
			MIN(a3.AptDateTime)
		FROM appointment a3
		INNER JOIN procedurelog pl
			ON pl.AptNum = a3.AptNum
		INNER JOIN procedurecode pc
			ON pc.CodeNum = pl.CodeNum
			AND IF(LENGTH(@RecallCodes) = 0, TRUE, FIND_IN_SET(pc.ProcCode, @RecallCodes)) -- Code filter
		WHERE a3.PatNum = p.PatNum
			AND a3.AptStatus = 1 -- Scheduled
			AND a3.AptDateTime > CURDATE() + INTERVAL 1 DAY
	), '') AS 'NextRecallAppt'
	,IFNULL(c.Abbr, 'Unassigned') AS 'Clinic'
FROM patient p
INNER JOIN appointment a
	ON a.PatNum = p.PatNum
	AND a.AptDateTime BETWEEN DATE(@FromDate) AND DATE(@ToDate) + INTERVAL 1 DAY
	AND a.AptStatus = 2 -- Complete
LEFT JOIN clinic c
	ON p.ClinicNum = c.ClinicNum
WHERE IF(LENGTH(@Clinics) = 0, TRUE, FIND_IN_SET(IFNULL(c.Abbr, 'Unassigned'), @Clinics)) -- Clinic Filter
GROUP BY p.PatNum
ORDER BY p.PatNum
LIMIT {batch_size} OFFSET {offset};
"""

                # Execute the batch query
                request_body = {"SqlCommand": recall_query}
                batch_results = self._make_request("queries/ShortQuery", method="PUT", json_body=request_body)
                
                if not batch_results or len(batch_results) == 0:
                    logger.info(f"No more recall retention records found at offset {offset}")
                    break
                    
                logger.info(f"Got {len(batch_results)} recall retention records in this batch")
                all_recall_records.extend(batch_results)
                
                # If we got less than batch_size, we've reached the end
                if len(batch_results) < batch_size:
                    logger.info(f"Last recall retention batch - got {len(batch_results)} records")
                    break
                    
                offset += batch_size
                
                # Add rate limiting between batches
                time.sleep(self.rate_limit_delay)
            
            logger.info(f"Retrieved {len(all_recall_records)} total recall retention records")
            
            if not all_recall_records:
                logger.warning("No recall retention records found")
                return {}
            
            # Count LastRecallAppt and NextRecallAppt from ALL records
            last_recall_count = 0
            next_recall_count = 0
            
            for record in all_recall_records:
                # Count non-empty LastRecallAppt entries
                if record.get('LastRecallAppt') and record.get('LastRecallAppt').strip():
                    last_recall_count += 1
                    
                # Count non-empty NextRecallAppt entries  
                if record.get('NextRecallAppt') and record.get('NextRecallAppt').strip():
                    next_recall_count += 1
            
            # Calculate retention rate
            retention_rate = (next_recall_count / last_recall_count * 100) if last_recall_count > 0 else 0.0
            
            recall_data = {
                "raw_records": all_recall_records,
                "last_recall_count": last_recall_count,
                "next_recall_count": next_recall_count, 
                "retention_rate": retention_rate,
                "total_patients": len(all_recall_records),
                "from_date": from_date,
                "to_date": to_date,
                "recall_codes": recall_codes,
                "clinics": clinics
            }
            
            logger.info(f"Recall retention analysis: {last_recall_count} LastRecallAppt, {next_recall_count} NextRecallAppt, {retention_rate:.2f}% retention rate")
            
            return recall_data
            
        except Exception as e:
            logger.error(f"Failed to get recall retention data: {e}")
            return {}

    def get_dentical_patients_data(self, start_date: str, end_date: str, clinic_list: str = "") -> Dict[str, any]:
        """
        Get Denti-Cal patients data using the "Exec - Number of Dentical patients" query
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format  
            clinic_list: Comma-separated clinic abbreviations (e.g., 'Encino' or 'Puri,Main')
            
        Returns:
            Dict containing Denti-Cal patients data by clinic
        """
        try:
            logger.info(f"Getting Denti-Cal patients data from {start_date} to {end_date} for clinics: {clinic_list or 'All'}")
            
            # The "Exec - Number of Dentical patients" SQL query
            dentical_query = f"""
/* Total Denti-Cal patients with completed appts by clinic in date range */
SET @StartDate='{start_date}',
    @EndDate='{end_date}',
    @ClinicList='{clinic_list}';  -- comma-separated abbreviations ok (e.g., 'Puri,Main')

SELECT 
    cl.Abbr AS Clinic,
    COUNT(DISTINCT apt.PatNum) AS Total_DentiCal_Patients
FROM appointment apt
JOIN clinic   cl  ON cl.ClinicNum = apt.ClinicNum
JOIN patient  p   ON p.PatNum = apt.PatNum
JOIN patplan  pp  ON pp.PatNum = p.PatNum
JOIN inssub   iss ON iss.InsSubNum = pp.InsSubNum
JOIN insplan  ip  ON ip.PlanNum = iss.PlanNum
JOIN carrier  ca  ON ca.CarrierNum = ip.CarrierNum
WHERE apt.AptStatus = 2  -- completed
  AND FIND_IN_SET(cl.Abbr, @ClinicList)
  AND apt.AptDateTime >= @StartDate
  AND apt.AptDateTime <  @EndDate + INTERVAL 1 DAY
  AND (
        ca.CarrierName LIKE '%Denti%'
     OR ca.CarrierName LIKE '%Medi-Cal Dental%'
     OR ca.CarrierName LIKE '%Medi Cal Dental%'
     OR ca.CarrierName LIKE '%MediCal Dental%'
      )
GROUP BY cl.Abbr
ORDER BY cl.Abbr;
"""

            # Execute the query
            request_body = {"SqlCommand": dentical_query}
            logger.info("Making request to queries/ShortQuery for Denti-Cal patients data")
            
            dentical_results = self._make_request("queries/ShortQuery", method="PUT", json_body=request_body)
            time.sleep(self.rate_limit_delay)
            
            if not isinstance(dentical_results, list):
                logger.warning("Denti-Cal patients query returned non-list result")
                return {}
                
            logger.info(f"Retrieved {len(dentical_results)} Denti-Cal clinic records")
            
            # Calculate totals
            total_dentical_patients = 0
            clinic_data = []
            
            for record in dentical_results:
                clinic_name = record.get('Clinic', 'Unknown')
                patient_count = int(record.get('Total_DentiCal_Patients', 0))
                total_dentical_patients += patient_count
                
                clinic_data.append({
                    'clinic': clinic_name,
                    'dentical_patients': patient_count
                })
            
            # Prepare return data
            dentical_data = {
                "clinic_breakdown": clinic_data,
                "total_dentical_patients": total_dentical_patients,
                "total_clinics": len(clinic_data),
                "start_date": start_date,
                "end_date": end_date,
                "clinic_list": clinic_list,
                "raw_records": dentical_results
            }
            
            logger.info(f"Denti-Cal patients analysis: {total_dentical_patients} total patients across {len(clinic_data)} clinics")
            
            return dentical_data
            
        except Exception as e:
            logger.error(f"Failed to get Denti-Cal patients data: {e}")
            return {}
