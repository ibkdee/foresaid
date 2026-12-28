# Method: CDC malaria survey forms

**Source.** CDC malaria health facility templates, commit 10bc5486fccea1347edd621499930fff1310e208. All five XLSForm workbooks are included.

**Cases.** Every special code stated in a label or hint as "Enter 'N'" or "and 'N' for" on a whole-number question. The patterns from the instructions trial were also tried.

**Checks.** The original files are tested with the standard ODK validator. Where cases exist, Foresaid runs on a copy with skip logic removed, so that each question can be reached. Limits that depend on another answer are excluded, and all exclusions and errors are recorded. An unsupported case is never counted as a pass. The trial tests answer limits one question at a time and does not simulate an interview.
