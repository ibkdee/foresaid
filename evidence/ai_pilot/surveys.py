"""Four invented survey modules. Each has questions with logic, and a brief that states the intent in plain words.

Question: (type, name, label, relevant, constraint). Every relevant or constraint is one logic cell.
"""
YN = {"yes_no": ["yes", "no"]}
SURVEYS = {
 "farm": dict(choices={**YN, "tenure": ["owned", "rented", "communal"], "crop": ["maize", "cassava", "rice", "none"]},
  questions=[
   ("integer", "age", "Age of the farmer in years", None, ". >= 18 and . <= 99"),
   ("select_one tenure", "tenure", "How is the main plot held?", None, None),
   ("integer", "rent_months", "For how many months is the plot rented?", "${tenure} = 'rented'", ". >= 1 and . <= 60"),
   ("select_one crop", "main_crop", "Main crop this season", None, None),
   ("select_one crop", "second_crop", "Second crop this season", "${main_crop} != 'none'", None),
   ("integer", "bags", "Bags of maize harvested", "${main_crop} = 'maize' or ${second_crop} = 'maize'", ". >= 0 and . <= 500"),
   ("select_one yes_no", "fertiliser", "Was fertiliser used on the main crop?", "${main_crop} != 'none'", None),
   ("integer", "fert_bags", "Bags of fertiliser used", "${fertiliser} = 'yes'", ". >= 1 and . <= 50"),
   ("select_one yes_no", "sold", "Was any of the harvest sold?", "${main_crop} != 'none'", None),
   ("integer", "sale_days", "Days between harvest and first sale", "${sold} = 'yes'", ". >= 0 and . <= 365"),
  ],
  brief="""1. The survey covers adult farmers aged 18 to 99, both ages included.
2. The length of the rental is asked only when the main plot is rented.
3. A rental lasts from 1 to 60 months.
4. A second crop is asked about only when there is a main crop.
5. Maize harvest is asked when maize is the main crop, the second crop, or both.
6. The maize harvest can be anything from 0 to 500 bags.
7. Fertiliser use is asked only when there is a main crop.
8. The number of fertiliser bags is asked only when fertiliser was used.
9. A farmer who used fertiliser used from 1 to 50 bags.
10. Sales are asked about only when there is a main crop.
11. Days to first sale is asked only when some of the harvest was sold.
12. A sale can happen on the day of harvest, which is 0 days, and up to 365 days after."""),
 "clinic": dict(choices={**YN, "sex": ["female", "male"], "visit": ["walk_in", "booked", "emergency"]},
  questions=[
   ("integer", "age", "Age of the patient in completed years", None, ". >= 0 and . <= 110"),
   ("select_one sex", "sex", "Sex of the patient", None, None),
   ("select_one visit", "visit", "Type of visit", None, None),
   ("select_one yes_no", "pregnant", "Is the patient pregnant?", "${sex} = 'female' and ${age} >= 12 and ${age} <= 49", None),
   ("integer", "weeks", "Weeks of pregnancy", "${pregnant} = 'yes'", ". >= 1 and . <= 42"),
   ("integer", "wait", "Minutes waited before being seen", "${visit} != 'emergency'", ". >= 0 and . <= 600"),
   ("select_one yes_no", "guardian", "Is a parent or guardian present?", "${age} < 18", None),
   ("select_one yes_no", "fever", "Does the patient have a fever?", None, None),
   ("integer", "fever_days", "Days of fever", "${fever} = 'yes'", ". >= 1 and . <= 30"),
   ("select_one yes_no", "malaria_test", "Was a malaria test done?", "${fever} = 'yes' or ${pregnant} = 'yes'", None),
  ],
  brief="""1. Patients of any age are included, from under 1 year (entered as 0) to 110.
2. Pregnancy is asked about only for female patients aged 12 to 49, both ages included.
3. Weeks of pregnancy is asked only when the patient is pregnant.
4. Weeks of pregnancy runs from 1 to 42.
5. Waiting time is asked for walk-in and booked visits. Emergency patients are not asked.
6. A patient may be seen at once, which is 0 minutes. The longest wait recorded is 600 minutes.
7. The presence of a guardian is asked only for patients under 18.
8. Days of fever is asked only when the patient has a fever.
9. A fever is recorded as lasting from 1 to 30 days.
10. The malaria test is asked about when the patient has a fever, is pregnant, or both."""),
 "school": dict(choices={**YN, "level": ["primary", "secondary", "not_enrolled"], "travel": ["walk", "bus", "bicycle"]},
  questions=[
   ("integer", "age", "Age of the child in years", None, ". >= 5 and . <= 17"),
   ("select_one level", "level", "School level now attended", None, None),
   ("integer", "primary_class", "Primary class", "${level} = 'primary'", ". >= 1 and . <= 6"),
   ("integer", "secondary_class", "Secondary class", "${level} = 'secondary'", ". >= 1 and . <= 6"),
   ("select_one travel", "travel", "Main way of getting to school", "${level} != 'not_enrolled'", None),
   ("integer", "bus_fare", "Daily bus fare in naira", "${travel} = 'bus'", ". >= 50 and . <= 5000"),
   ("integer", "absent", "School days missed in the last two weeks", "${level} != 'not_enrolled'", ". >= 0 and . <= 10"),
   ("select_one yes_no", "ill", "Was illness a reason for the absence?", "${absent} > 0", None),
   ("select_one yes_no", "works", "Did the child work for pay last week?", "${age} >= 10", None),
   ("integer", "work_hours", "Hours worked for pay last week", "${works} = 'yes'", ". >= 1 and . <= 84"),
  ],
  brief="""1. The survey covers children aged 5 to 17, both ages included.
2. Primary class is asked only for children in primary school.
3. Primary school has classes 1 to 6.
4. Secondary class is asked only for children in secondary school.
5. Secondary school has classes 1 to 6.
6. Travel to school is asked for every enrolled child and for no other child.
7. Bus fare is asked only for children who mainly travel by bus.
8. A daily bus fare is between 50 and 5000 naira, both included.
9. Days missed is asked for every enrolled child and for no other child.
10. There are 10 school days in two weeks, so days missed runs from 0 to 10.
11. Illness is asked about only when at least one day was missed.
12. Paid work is asked about only for children aged 10 and over.
13. Hours worked is asked only for children who worked for pay.
14. A child who worked did so for 1 to 84 hours."""),
 "loan": dict(choices={**YN, "source": ["bank", "cooperative", "family", "none"], "status": ["repaying", "repaid", "defaulted"]},
  questions=[
   ("integer", "members", "Number of people in the household", None, ". >= 1 and . <= 30"),
   ("select_one source", "source", "Source of the largest loan this year", None, None),
   ("integer", "rate", "Yearly interest rate in per cent", "${source} = 'bank' or ${source} = 'cooperative'", ". >= 0 and . <= 100"),
   ("select_one yes_no", "collateral", "Was collateral required?", "${source} = 'bank'", None),
   ("select_one status", "status", "Status of the loan", "${source} != 'none'", None),
   ("integer", "months_left", "Months left to repay", "${status} = 'repaying'", ". >= 1 and . <= 120"),
   ("integer", "missed", "Number of missed payments", "${status} != 'repaid'", ". >= 0 and . <= 60"),
   ("select_one yes_no", "contacted", "Has the lender made contact about missed payments?", "${missed} >= 3", None),
   ("select_one yes_no", "refused", "Was the household refused a loan this year?", "${source} = 'none'", None),
   ("integer", "refusals", "Number of times refused", "${refused} = 'yes'", ". >= 1 and . <= 12"),
  ],
  brief="""1. A household has from 1 to 30 people.
2. The interest rate is asked for bank and cooperative loans. Family loans and households with no loan are not asked.
3. The interest rate runs from 0 to 100 per cent. Interest-free loans exist.
4. Collateral is asked about only for bank loans.
5. Loan status is asked for every household that has a loan.
6. Months left is asked only when the loan is still being repaid.
7. Months left runs from 1 to 120.
8. Missed payments is asked for loans being repaid and loans in default. Repaid loans are not asked.
9. Missed payments runs from 0 to 60.
10. Contact by the lender is asked about once 3 or more payments have been missed.
11. Refusal is asked about only for households with no loan.
12. The number of refusals is asked only when the household was refused.
13. A refused household was refused from 1 to 12 times."""),
}
# "Missed payments" must also stay hidden when there is no loan at all, because status is then never asked.
SURVEYS["loan"]["questions"][6] = ("integer", "missed", "Number of missed payments",
                                   "${status} = 'repaying' or ${status} = 'defaulted'", ". >= 0 and . <= 60")
