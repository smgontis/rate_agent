
Premium Rate Processing Document
1. Overview
Nationwide (NW) shares the Premium Rate file based on Plan Code, Band, Gender, and Underwriting Class. This document explains how to interpret the rate file and prepare premium rates for the required plan codes and underwriting classes.

2. Reference Documents
•	Nationwide Premium Rate File (attached)
•	“Get Rate Record” sheet – contains the logic for interpreting premium rates based on Plan Code


3. Plan Code Structure
Each Plan Code is a composite key.
Using Plan Code 76009758 as an example, the digits represent the following:
Position	Description	Value
1	Mortality Code	7
2	Interest Code	6
3	EBS Code	0 (0 for basic plan, 1 for Employee Series 1 and 3 for employee series 3)

4	Plan Qualification	0
5–7	Basic Plan Code	975 (Professional / Life Full Paid)
8	Gender	8 = Female, 7 = Male, 4 = Unisex Male, 5 unisex Female
Example Interpretation:
•	76008758 represents Professional – Female rates.

4. Premium Rate Preparation for Plan Code 170 (Basic)
The premium rate file was prepared for Plan Code 170 using the following approach:
1.	Navigate to the “C_GROSS_PRM” sheet.
2.	Apply a filter on GP_PLAN = 76001707, where:
o	7 → Mortality
o	6 → Interest Code
o	0 → EBS Code 
o	0 → Plan Qualified
o	170 → Basic Plan Code
o	Last digit 7 → Gender Male
	(Use 8 for Female)
	(Use 4, Unisex Male and 5 for unisex female)

5. Column Definitions
•	GP_AGE – Age of the insured
•	GP_BAND – Premium Band
•	GP_BASIC_PREM (Column I) – Base premium rate for Standard (S) underwriting class
Use Column I (GP_BASIC_PREM) as the base premium for Standard underwriting class.

6. Premium Calculation by Underwriting Class
6.1 Standard (S)
•	Use GP_BASIC_PREM (Column I) directly.
6.2 Non‑Smoker (N)
•	Premium = GP_BASIC_PREM (Column I)
minus
GP_NS_DISC (Column K)
6.3 Preferred Non‑Smoker (P)
•	Premium = GP_BASIC_PREM (Column I)
minus
GP_PFD_DISC (Column J)
6.4 Preferred Smoker (T)
•	Standard rates are applicable .

7. Other Bands and Gender Handling
•	Repeat the same steps by changing GP_BAND values to generate rates for other bands.
•	Follow identical logic for Gender = Female (last digit 8 in Plan Code).

8. Supporting Files
•	Excel Rate File is attached for reference.
 

 
 
 
