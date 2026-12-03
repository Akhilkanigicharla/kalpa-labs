# Near-exam date sweep, Dec 2026 to Jun 2027 (A364) · checked 4 Dec 2026

Rule: a date goes into `exam-kits/dates.json` only when the exam body's own page or PDF (fetched 4 Dec 2026) **and** a second source agree. Disagreements are left out and noted here. Search snippets and Facebook or Instagram posts were never used as the official source.

## Added to dates.json (15 rows)

| Kit | Event | Date | Official source (fetched today) | Second source |
|---|---|---|---|---|
| ibps-rrb-clerk | Prelims days 1, 2, 3 | 6, 12, 13 Dec 2026 | IBPS tentative calendar 2026-27 PDF, ibps.in (dated 16.01.2026) | careerpower.in, bankersadda.com, Times of India |
| ibps-rrb-po | Officer Scale I mains | 20 Dec 2026 | same IBPS PDF | same |
| ibps-clerk | Mains | 27 Dec 2026 | same IBPS PDF | same |
| ibps-rrb-clerk | Mains | 30 Jan 2027 | same IBPS PDF | same |
| ctet | 22nd CTET, exam days | 12 and 13 Dec 2026 | CBSE public notice 14.09.2026 on ctet.nic.in | careerpower.in, adda247.com (city slip out 27 Nov) |
| tg-tet | Last date to apply | 10 Dec 2026 | TGTET-January-2027 notification Rc.No.555, tgtet.aptonline.in | sakshi.com, pw.live, careerpower.in |
| tg-tet | Hall tickets from | 28 Dec 2026 | same | YouTube/Instagram summaries + pw.live |
| tg-tet | Exam window | 3 to 15 Jan 2027 | same | same |
| tg-tet | Results (between 8 and 12 Feb) | 8 Feb 2027 | same | Instagram summary of the same notice |
| tslprb-constable | PC preliminary written test (board: "likely", forenoon) | 20 Dec 2026 | TSLPRB press note 17.09.2026, tgprb.in | testbook.com, adda247.com |
| ssc-chsl | Tier-I window ends | 31 Dec 2026 | SSC notice 01.10.2026, ssc.gov.in | testbook.com, adda247.com, careerpower.in |

The IBPS calendar and the TSLPRB press note both call their dates tentative, so the event text says "(tentative)".

## Left out: official and second source disagree

- **upsc-cse**: UPSC's own calendar page (upsc.gov.in/examination-calendar, fetched today) says notification **12 Jan 2027**, prelims **22 May 2027** (a Saturday). Vajiram, Testbook, Unacademy and Sanskriti IAS all say **13 Jan / 23 May 2027** (a Sunday). Recheck the Annual Calendar 2027 PDF on upsc.gov.in before adding.
- **ssc-chsl start**: SSC notice 01.10.2026 says the Tier-I window starts **30 Nov 2026**; testbook, adda247, careerpower and mahendras say it was revised to **3 Dec 2026**. No revised SSC notice found, so only the end date (31 Dec, all agree) was added.

## Reported, but the official page could not be read today (not added, "unverified")

- **appsc-group-1**: Notification 07/2026, prelims (screening) **24 Jan 2027** per adda247, testbook, careerpower. psc.ap.gov.in PDFs reset the connection today.
- **appsc-group-2**: Notification 37/2026 (detailed notification listed on portal-psc.ap.gov.in, 10 Nov 2026), screening test **21 Feb 2027** per adda247 and an Instagram summary; the last date to apply differs between sources (30 Nov vs 11 Dec).
- **ap-police-constable**: SLPRB AP notification 26 Nov 2026 (Rc.No.91/SLPRB/Rect.2/2026), apply 27 Nov to 16 Dec 2026, preliminary test **31 Jan 2027** per testbook, careerpower, Times of India. slprb.ap.gov.in did not load today.
- **ap-dsc-sgt, ap-dsc-sa**: AP DSC 2026 notified 5 Nov 2026 (2,721 posts, careerpower, adda247). Exam dates "20 Dec 2026 to 13 Jan 2027" appear only in a Facebook post; tet2dsc.apcfss.in needs JavaScript and could not be read.
- **rrb-ntpc**: Graduate CBT-1 (CEN 06/2026) **23, 24, 28, 29, 30, 31 Dec 2026** per adda247 and jagranjosh, citing an RRB notice of 1 Dec 2026. The notice PDF on rrb.indianrailways.gov.in refused our fetcher. Undergraduate CBT-1 (CEN 07/2026): "first week of January 2027", tentative.

## Not yet notified (no official date between Dec 2026 and Jun 2027)

| Kit | What is known | Source |
|---|---|---|
| ap-tet | Last session held Aug 2026; no new AP TET notice found | prepme.in, uplyft.study |
| ibps-po | Mains held 4 Oct 2026; interview and final result dates not announced | IBPS calendar PDF |
| rrb-group-d | CEN 09/2025 CBT held Aug 2026, result 12 Nov 2026; PET dates not on an official page | guidely.in, adda247 |
| sbi-po | 2026-27 cycle at interview stage ("interview call letter available"); no dated event; next notification not out | sbi.bank.in careers page (fetched today) |
| ssc-cgl | Tier-I held 30 Sep to 30 Oct 2026; Tier-II only "December 2026" (month, tentative) | SSC notices 12.09.2026 and CGL advert, ssc.gov.in |
| ssc-gd | 2027 exam: calendar says "January to March 2027"; notification not yet on ssc.gov.in | SSC calendar 2026-27 |
| ssc-mts | 2026 exam date "TBA" | testbook, adda247 |
| tgpsc-group-1/2/3/4 | No new Group notifications; TGPSC's 28-30 Dec 2026 exams are for other posts | sakshi.com, adda247 |
| ts-dsc-sgt, ts-dsc-sa | No new TG DSC notification (checked by prepme 5 Nov 2026) | prepme.in |

## GATE 2027 (not one of the 27, used by A365)
gate2027.iitm.ac.in/important_dates (fetched today) still shows exam days 6, 7, 13, 14, 20, 21 Feb 2027, city allotment 4 Jan 2027, admit card "TBA", results 19 Mar 2027. Only the exam weekends are in dates.json (already there); city slip and result need a second source before adding.

## Next sweep
Re-run in the week of 14 Dec 2026: UPSC calendar PDF, SSC GD notification, RRB NTPC notice (try from a GitHub Actions runner), APPSC and SLPRB AP PDFs, AP DSC schedule.
