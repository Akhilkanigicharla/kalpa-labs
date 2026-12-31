# A585 results (simulated, fixed $10K, the bot's own lot and daily rules)

Prices 2009-01-01 20:31:00 to 2026-12-11 20:07:00; 21,189 entries; 102 inputs.

Look-ahead test: 2460 trades compared, inputs that changed and were dropped: none.

Choice: {'pbo': 0.297, 'dsr_demo': 0.0, 'R': {'menu': 'his breakeven rule on every trade', 'passed': [], 'chosen': None, 'weak_check': False, 'shown': 'lgbm20 R may skip'}, 'F': {'menu': 'may use v2.2: breaks his breakeven rule on some trades', 'passed': [], 'chosen': None, 'weak_check': False, 'shown': 'ens F may skip'}}

## 2017-2024, double costs (used to choose)
| Version | Profit | Worst drop | Losing years | Trades | Winners / losers | Avg win / loss | Reached +0.5R, then lost |
|---|---|---|---|---|---|---|---|
| lgbm20 R may skip (his rule on every trade) | -$1,234 | $2,768 | 6 | 5,558 | 3,450 / 2,108 | $6.19 / -$10.71 | 75 |
| ens F may skip (BREAKS his rule on some trades) | -$140 | $3,223 | 4 | 5,507 | 3,113 / 2,394 | $9.84 / -$12.86 | 361 |
| DEMO now (v2.6 brain + sizer) | -$3,775 | $4,523 | 6 | 7,130 | 3,891 / 3,239 | $7.86 / -$10.6 | 534 |
| His rule alone (A) | -$4,331 | $4,578 | 7 | 7,866 | 4,801 / 3,065 | $4.42 / -$8.33 | 103 |
| v2.2 alone (B) | -$2,276 | $3,794 | 5 | 7,394 | 3,012 / 4,382 | $11.9 / -$8.7 | 1560 |
| Breakeven then own exit (C) | -$3,066 | $3,523 | 7 | 7,859 | 4,736 / 3,123 | $4.75 / -$8.18 | 126 |
| C + lock at 1.5R (D) | -$3,373 | $3,759 | 7 | 7,865 | 4,794 / 3,071 | $4.62 / -$8.31 | 104 |
| Setups' own exits, no breakeven (reference) | -$529 | $3,770 | 4 | 7,080 | 2,068 / 5,012 | $20.06 / -$8.38 | 2287 |
| DEMO brain, small lots kept at 0.01 | -$4,069 | $4,808 | 6 | 7,835 | 4,309 / 3,526 | $7.42 / -$10.22 | 559 |
| DEMO before the clock fix of 25 Dec (hour read in UTC) | -$3,502 | $4,001 | 5 | 7,247 | 3,955 / 3,292 | $8.2 / -$10.91 | 546 |
| ens R may skip (his rule on every trade) | -$1,515 | $3,191 | 5 | 5,552 | 3,455 / 2,097 | $7.03 / -$12.3 | 70 |
| lgbm R may skip (his rule on every trade) | -$1,996 | $3,464 | 6 | 5,730 | 3,551 / 2,179 | $6.6 / -$11.66 | 73 |
| tabicl R may skip (his rule on every trade) | -$1,862 | $3,228 | 5 | 5,570 | 3,442 / 2,128 | $6.72 / -$11.74 | 73 |
| ridge R may skip (his rule on every trade) | -$2,744 | $3,695 | 5 | 5,293 | 3,266 / 2,027 | $6.79 / -$12.29 | 66 |
| lgbm20 R size only (his rule on every trade) | -$2,707 | $3,560 | 6 | 7,955 | 4,865 / 3,090 | $5.15 / -$8.99 | 107 |
| lgbm R size only (his rule on every trade) | -$3,366 | $4,236 | 6 | 7,933 | 4,836 / 3,097 | $5.41 / -$9.53 | 107 |
| ens R size only (his rule on every trade) | -$3,453 | $4,259 | 6 | 7,917 | 4,834 / 3,083 | $5.42 / -$9.62 | 105 |
| lgbm10 R may skip (his rule on every trade) | -$2,784 | $3,410 | 5 | 5,673 | 3,484 / 2,189 | $6.99 / -$12.4 | 81 |
| gru R may skip (his rule on every trade) | -$3,113 | $3,711 | 6 | 5,428 | 3,367 / 2,061 | $6.44 / -$12.03 | 70 |
| tabicl R size only (his rule on every trade) | -$3,284 | $3,856 | 6 | 7,931 | 4,837 / 3,094 | $5.31 / -$9.37 | 106 |
| ridge R size only (his rule on every trade) | -$3,903 | $4,366 | 6 | 7,918 | 4,834 / 3,084 | $5.24 / -$9.48 | 104 |
| lgbm10 R size only (his rule on every trade) | -$3,838 | $4,267 | 6 | 7,912 | 4,823 / 3,089 | $5.5 / -$9.83 | 107 |
| base R may skip (his rule on every trade) | -$3,498 | $3,884 | 5 | 5,367 | 3,297 / 2,070 | $7.69 / -$13.94 | 74 |
| gru R size only (his rule on every trade) | -$4,213 | $4,496 | 7 | 7,911 | 4,828 / 3,083 | $5.14 / -$9.41 | 104 |
| base R size only (his rule on every trade) | -$4,515 | $4,681 | 6 | 7,884 | 4,809 / 3,075 | $5.72 / -$10.42 | 104 |
| tabicl F may skip (BREAKS his rule on some trades) | -$968 | $3,624 | 4 | 5,640 | 3,201 / 2,439 | $8.74 / -$11.86 | 334 |
| lgbm F may skip (BREAKS his rule on some trades) | -$1,063 | $3,542 | 6 | 5,627 | 3,051 / 2,576 | $10.03 / -$12.3 | 511 |
| ens F size only (BREAKS his rule on some trades) | -$2,024 | $4,206 | 5 | 7,858 | 4,477 / 3,381 | $7.27 / -$10.23 | 408 |
| gru F may skip (BREAKS his rule on some trades) | -$1,921 | $3,851 | 6 | 5,398 | 3,038 / 2,360 | $9.44 / -$12.96 | 351 |
| lgbm20 F may skip (BREAKS his rule on some trades) | -$1,818 | $3,104 | 7 | 5,423 | 2,939 / 2,484 | $8.98 / -$11.35 | 485 |
| lgbm F size only (BREAKS his rule on some trades) | -$2,820 | $4,704 | 6 | 7,811 | 4,307 / 3,504 | $7.61 / -$10.16 | 573 |
| ridge F may skip (BREAKS his rule on some trades) | -$2,753 | $4,413 | 5 | 5,273 | 2,914 / 2,359 | $9.53 / -$12.94 | 381 |
| tabicl F size only (BREAKS his rule on some trades) | -$2,645 | $4,158 | 5 | 7,867 | 4,488 / 3,379 | $6.76 / -$9.76 | 403 |
| lgbm10 F may skip (BREAKS his rule on some trades) | -$1,769 | $2,744 | 6 | 5,609 | 3,050 / 2,559 | $10.45 / -$13.15 | 467 |
| gru F size only (BREAKS his rule on some trades) | -$3,013 | $4,537 | 6 | 7,876 | 4,501 / 3,375 | $7.06 / -$10.31 | 377 |
| base F may skip (BREAKS his rule on some trades) | -$2,808 | $4,053 | 5 | 5,044 | 2,897 / 2,147 | $10.59 / -$15.6 | 250 |
| lgbm10 F size only (BREAKS his rule on some trades) | -$2,980 | $4,109 | 6 | 7,845 | 4,367 / 3,478 | $7.77 / -$10.62 | 513 |
| ridge F size only (BREAKS his rule on some trades) | -$3,825 | $5,169 | 5 | 7,867 | 4,437 / 3,430 | $7.01 / -$10.18 | 443 |
| lgbm20 F size only (BREAKS his rule on some trades) | -$3,087 | $4,068 | 7 | 7,830 | 4,345 / 3,485 | $6.98 / -$9.59 | 545 |
| base F size only (BREAKS his rule on some trades) | -$3,743 | $4,612 | 5 | 7,876 | 4,594 / 3,282 | $7.35 / -$11.42 | 313 |

## 2025 to Dec 2026, double costs (weak check, seen before)
| Version | Profit | Worst drop | Losing years | Trades | Winners / losers | Avg win / loss | Reached +0.5R, then lost |
|---|---|---|---|---|---|---|---|
| lgbm20 R may skip (his rule on every trade) | $898 | $1,406 | 1 | 880 | 538 / 342 | $11.63 / -$15.67 | 8 |
| ens F may skip (BREAKS his rule on some trades) | $2,576 | $1,191 | 0 | 967 | 547 / 420 | $19.25 / -$18.94 | 64 |
| DEMO now (v2.6 brain + sizer) | $2,014 | $808 | 0 | 705 | 401 / 304 | $17.98 / -$17.09 | 58 |
| His rule alone (A) | $147 | $909 | 1 | 910 | 564 / 346 | $8.9 / -$14.09 | 10 |
| v2.2 alone (B) | $3,027 | $1,080 | 0 | 871 | 399 / 472 | $24.41 / -$14.22 | 148 |
| Breakeven then own exit (C) | $642 | $971 | 1 | 907 | 541 / 366 | $10.28 / -$13.45 | 18 |
| C + lock at 1.5R (D) | $827 | $918 | 1 | 910 | 561 / 349 | $10.18 / -$13.99 | 13 |
| Setups' own exits, no breakeven (reference) | $2,006 | $1,488 | 0 | 840 | 272 / 568 | $35.3 / -$13.37 | 244 |
| DEMO brain, small lots kept at 0.01 | $2,269 | $971 | 0 | 1,072 | 613 / 459 | $16.25 / -$16.76 | 69 |
| DEMO before the clock fix of 25 Dec (hour read in UTC) | $2,907 | $1,001 | 0 | 759 | 419 / 340 | $21.22 / -$17.59 | 62 |
| ens R may skip (his rule on every trade) | $534 | $1,376 | 1 | 1,004 | 634 / 370 | $11.91 / -$18.97 | 10 |
| lgbm R may skip (his rule on every trade) | $520 | $1,264 | 1 | 932 | 581 / 351 | $11.24 / -$17.13 | 11 |
| tabicl R may skip (his rule on every trade) | $1,005 | $906 | 1 | 970 | 610 / 360 | $11.58 / -$16.83 | 8 |
| ridge R may skip (his rule on every trade) | $1,165 | $1,249 | 1 | 967 | 609 / 358 | $13.72 / -$20.08 | 11 |
| lgbm20 R size only (his rule on every trade) | $1,784 | $1,301 | 1 | 1,061 | 650 / 411 | $12.36 / -$15.21 | 14 |
| lgbm R size only (his rule on every trade) | $580 | $1,223 | 1 | 1,069 | 652 / 417 | $11.3 / -$16.27 | 16 |
| ens R size only (his rule on every trade) | $438 | $1,334 | 1 | 1,120 | 691 / 429 | $11.52 / -$17.53 | 13 |
| lgbm10 R may skip (his rule on every trade) | $852 | $1,064 | 1 | 952 | 588 / 364 | $13.02 / -$18.69 | 13 |
| gru R may skip (his rule on every trade) | $793 | $1,249 | 1 | 1,012 | 631 / 381 | $12.78 / -$19.09 | 13 |
| tabicl R size only (his rule on every trade) | $878 | $1,160 | 1 | 1,160 | 726 / 434 | $11.12 / -$16.57 | 13 |
| ridge R size only (his rule on every trade) | $908 | $1,419 | 1 | 1,130 | 698 / 432 | $12.41 / -$17.95 | 13 |
| lgbm10 R size only (his rule on every trade) | $811 | $1,054 | 1 | 1,113 | 690 / 423 | $11.7 / -$17.17 | 13 |
| base R may skip (his rule on every trade) | $519 | $1,125 | 1 | 885 | 567 / 318 | $13.03 / -$21.6 | 10 |
| gru R size only (his rule on every trade) | $692 | $1,278 | 1 | 1,139 | 705 / 434 | $11.82 / -$17.6 | 14 |
| base R size only (his rule on every trade) | $349 | $1,255 | 1 | 1,063 | 664 / 399 | $11.39 / -$18.08 | 12 |
| tabicl F may skip (BREAKS his rule on some trades) | $2,035 | $940 | 1 | 934 | 533 / 401 | $16.47 / -$16.82 | 57 |
| lgbm F may skip (BREAKS his rule on some trades) | $3,470 | $1,057 | 0 | 805 | 446 / 359 | $21.21 / -$16.68 | 56 |
| ens F size only (BREAKS his rule on some trades) | $2,449 | $1,136 | 0 | 1,097 | 614 / 483 | $17.85 / -$17.61 | 65 |
| gru F may skip (BREAKS his rule on some trades) | $1,774 | $1,241 | 0 | 990 | 575 / 415 | $17.43 / -$19.88 | 51 |
| lgbm20 F may skip (BREAKS his rule on some trades) | $2,050 | $1,175 | 0 | 748 | 407 / 341 | $17.74 / -$15.16 | 52 |
| lgbm F size only (BREAKS his rule on some trades) | $3,698 | $1,081 | 0 | 1,004 | 560 / 444 | $19.03 / -$15.67 | 61 |
| ridge F may skip (BREAKS his rule on some trades) | $2,429 | $1,078 | 0 | 961 | 533 / 428 | $21.41 / -$20.99 | 80 |
| tabicl F size only (BREAKS his rule on some trades) | $1,752 | $1,126 | 1 | 1,111 | 629 / 482 | $15.58 / -$16.69 | 62 |
| lgbm10 F may skip (BREAKS his rule on some trades) | $2,450 | $825 | 0 | 932 | 538 / 394 | $18.56 / -$19.13 | 47 |
| gru F size only (BREAKS his rule on some trades) | $1,682 | $1,261 | 0 | 1,119 | 652 / 467 | $15.79 / -$18.44 | 52 |
| base F may skip (BREAKS his rule on some trades) | $1,379 | $1,062 | 0 | 789 | 467 / 322 | $21.02 / -$26.2 | 42 |
| lgbm10 F size only (BREAKS his rule on some trades) | $2,344 | $863 | 0 | 1,099 | 644 / 455 | $16.1 / -$17.64 | 47 |
| ridge F size only (BREAKS his rule on some trades) | $2,060 | $1,201 | 0 | 1,122 | 620 / 502 | $18.75 / -$19.05 | 82 |
| lgbm20 F size only (BREAKS his rule on some trades) | $2,548 | $1,335 | 0 | 998 | 554 / 444 | $16.72 / -$15.12 | 63 |
| base F size only (BREAKS his rule on some trades) | $1,150 | $1,208 | 1 | 1,075 | 632 / 443 | $16.19 / -$20.5 | 44 |

## 2017-2024, normal costs
| Version | Profit | Worst drop | Losing years | Trades | Winners / losers | Avg win / loss | Reached +0.5R, then lost |
|---|---|---|---|---|---|---|---|
| lgbm20 R may skip (his rule on every trade) | $1,127 | $2,278 | 4 | 5,562 | 3,538 / 2,024 | $6.47 / -$10.75 | 75 |
| ens F may skip (BREAKS his rule on some trades) | $2,361 | $2,501 | 4 | 5,522 | 3,240 / 2,282 | $9.92 / -$13.05 | 364 |
| DEMO now (v2.6 brain + sizer) | -$967 | $2,398 | 5 | 7,150 | 4,048 / 3,102 | $7.94 / -$10.67 | 534 |
| His rule alone (A) | -$1,652 | $2,401 | 5 | 7,882 | 4,941 / 2,941 | $4.64 / -$8.36 | 103 |
| v2.2 alone (B) | $280 | $2,219 | 3 | 7,422 | 3,208 / 4,213 | $11.55 / -$8.73 | 1564 |
| Breakeven then own exit (C) | -$395 | $2,416 | 6 | 7,879 | 4,904 / 2,975 | $4.93 / -$8.26 | 126 |
| C + lock at 1.5R (D) | -$695 | $2,246 | 5 | 7,882 | 4,940 / 2,942 | $4.84 / -$8.36 | 104 |
| Setups' own exits, no breakeven (reference) | $1,968 | $2,814 | 2 | 7,111 | 2,275 / 4,836 | $18.66 / -$8.37 | 2294 |
| DEMO brain, small lots kept at 0.01 | -$1,143 | $2,474 | 5 | 7,857 | 4,479 / 3,378 | $7.51 / -$10.29 | 560 |
| DEMO before the clock fix of 25 Dec (hour read in UTC) | -$600 | $2,105 | 4 | 7,265 | 4,109 / 3,156 | $8.29 / -$10.99 | 549 |
| ens R may skip (his rule on every trade) | $995 | $2,433 | 4 | 5,562 | 3,575 / 1,987 | $7.26 / -$12.55 | 70 |
| lgbm R may skip (his rule on every trade) | $537 | $2,668 | 4 | 5,741 | 3,675 / 2,066 | $6.83 / -$11.88 | 73 |
| tabicl R may skip (his rule on every trade) | $562 | $2,539 | 4 | 5,585 | 3,570 / 2,015 | $6.93 / -$11.99 | 73 |
| ridge R may skip (his rule on every trade) | -$341 | $2,966 | 4 | 5,303 | 3,376 / 1,927 | $7.03 / -$12.49 | 66 |
| lgbm20 R size only (his rule on every trade) | $181 | $2,891 | 5 | 7,971 | 5,006 / 2,965 | $5.38 / -$9.03 | 107 |
| lgbm R size only (his rule on every trade) | -$341 | $3,437 | 5 | 7,951 | 4,984 / 2,967 | $5.64 / -$9.6 | 107 |
| ens R size only (his rule on every trade) | -$482 | $3,166 | 5 | 7,933 | 4,977 / 2,956 | $5.65 / -$9.68 | 105 |
| lgbm10 R may skip (his rule on every trade) | -$205 | $2,731 | 5 | 5,682 | 3,607 / 2,075 | $7.22 / -$12.65 | 81 |
| gru R may skip (his rule on every trade) | -$708 | $2,789 | 5 | 5,436 | 3,465 / 1,971 | $6.7 / -$12.14 | 70 |
| tabicl R size only (his rule on every trade) | -$383 | $3,069 | 5 | 7,949 | 4,984 / 2,965 | $5.54 / -$9.44 | 106 |
| ridge R size only (his rule on every trade) | -$973 | $3,111 | 5 | 7,935 | 4,982 / 2,953 | $5.47 / -$9.55 | 104 |
| lgbm10 R size only (his rule on every trade) | -$811 | $3,298 | 5 | 7,928 | 4,968 / 2,960 | $5.73 / -$9.89 | 107 |
| base R may skip (his rule on every trade) | -$802 | $2,858 | 5 | 5,383 | 3,420 / 1,963 | $7.93 / -$14.23 | 74 |
| gru R size only (his rule on every trade) | -$1,308 | $3,262 | 5 | 7,928 | 4,973 / 2,955 | $5.37 / -$9.47 | 104 |
| base R size only (his rule on every trade) | -$1,328 | $3,095 | 5 | 7,901 | 4,953 / 2,948 | $5.97 / -$10.48 | 104 |
| tabicl F may skip (BREAKS his rule on some trades) | $1,504 | $3,046 | 4 | 5,659 | 3,346 / 2,313 | $8.81 / -$12.09 | 334 |
| lgbm F may skip (BREAKS his rule on some trades) | $1,474 | $2,823 | 4 | 5,634 | 3,170 / 2,464 | $10.11 / -$12.41 | 512 |
| ens F size only (BREAKS his rule on some trades) | $913 | $3,287 | 4 | 7,881 | 4,633 / 3,248 | $7.41 / -$10.29 | 411 |
| gru F may skip (BREAKS his rule on some trades) | $444 | $3,087 | 4 | 5,409 | 3,152 / 2,257 | $9.54 / -$13.12 | 354 |
| lgbm20 F may skip (BREAKS his rule on some trades) | $538 | $1,906 | 3 | 5,430 | 3,042 / 2,388 | $9.12 / -$11.39 | 485 |
| lgbm F size only (BREAKS his rule on some trades) | $163 | $3,599 | 5 | 7,828 | 4,462 / 3,366 | $7.74 / -$10.21 | 573 |
| ridge F may skip (BREAKS his rule on some trades) | -$369 | $3,408 | 4 | 5,285 | 3,040 / 2,245 | $9.59 / -$13.15 | 384 |
| tabicl F size only (BREAKS his rule on some trades) | $269 | $3,350 | 5 | 7,894 | 4,647 / 3,247 | $6.91 / -$9.81 | 405 |
| lgbm10 F may skip (BREAKS his rule on some trades) | $783 | $1,847 | 4 | 5,620 | 3,181 / 2,439 | $10.47 / -$13.34 | 468 |
| gru F size only (BREAKS his rule on some trades) | -$152 | $3,579 | 5 | 7,897 | 4,664 / 3,233 | $7.18 / -$10.4 | 380 |
| base F may skip (BREAKS his rule on some trades) | -$213 | $2,581 | 4 | 5,062 | 3,031 / 2,031 | $10.64 / -$15.99 | 250 |
| lgbm10 F size only (BREAKS his rule on some trades) | $33 | $2,656 | 5 | 7,865 | 4,526 / 3,339 | $7.88 / -$10.67 | 514 |
| ridge F size only (BREAKS his rule on some trades) | -$924 | $3,569 | 4 | 7,888 | 4,603 / 3,285 | $7.12 / -$10.26 | 445 |
| lgbm20 F size only (BREAKS his rule on some trades) | -$226 | $2,140 | 4 | 7,851 | 4,502 / 3,349 | $7.11 / -$9.62 | 545 |
| base F size only (BREAKS his rule on some trades) | -$593 | $2,678 | 4 | 7,895 | 4,738 / 3,157 | $7.52 / -$11.48 | 313 |

## 2025 to Dec 2026, normal costs
| Version | Profit | Worst drop | Losing years | Trades | Winners / losers | Avg win / loss | Reached +0.5R, then lost |
|---|---|---|---|---|---|---|---|
| lgbm20 R may skip (his rule on every trade) | $1,081 | $1,339 | 1 | 883 | 557 / 326 | $11.46 / -$16.27 | 8 |
| ens F may skip (BREAKS his rule on some trades) | $2,778 | $1,153 | 0 | 972 | 570 / 402 | $18.73 / -$19.65 | 64 |
| DEMO now (v2.6 brain + sizer) | $2,179 | $781 | 0 | 705 | 412 / 293 | $17.73 / -$17.5 | 58 |
| His rule alone (A) | $343 | $809 | 1 | 910 | 573 / 337 | $8.98 / -$14.25 | 10 |
| v2.2 alone (B) | $3,187 | $1,031 | 0 | 874 | 416 / 458 | $23.63 / -$14.51 | 149 |
| Breakeven then own exit (C) | $820 | $926 | 0 | 910 | 559 / 351 | $10.17 / -$13.85 | 19 |
| C + lock at 1.5R (D) | $1,022 | $851 | 0 | 910 | 570 / 340 | $10.23 / -$14.15 | 13 |
| Setups' own exits, no breakeven (reference) | $2,211 | $1,394 | 0 | 847 | 301 / 546 | $32.29 / -$13.75 | 245 |
| DEMO brain, small lots kept at 0.01 | $2,492 | $931 | 0 | 1,073 | 624 / 449 | $16.19 / -$16.95 | 69 |
| DEMO before the clock fix of 25 Dec (hour read in UTC) | $3,080 | $973 | 0 | 759 | 430 / 329 | $20.9 / -$17.96 | 62 |
| ens R may skip (his rule on every trade) | $751 | $1,270 | 1 | 1,008 | 654 / 354 | $11.79 / -$19.65 | 10 |
| lgbm R may skip (his rule on every trade) | $715 | $1,216 | 1 | 935 | 602 / 333 | $11.08 / -$17.88 | 11 |
| tabicl R may skip (his rule on every trade) | $1,209 | $830 | 1 | 972 | 620 / 352 | $11.62 / -$17.04 | 8 |
| ridge R may skip (his rule on every trade) | $1,382 | $1,146 | 1 | 968 | 628 / 340 | $13.53 / -$20.93 | 11 |
| lgbm20 R size only (his rule on every trade) | $2,007 | $1,240 | 1 | 1,065 | 671 / 394 | $12.2 / -$15.68 | 15 |
| lgbm R size only (his rule on every trade) | $806 | $1,167 | 1 | 1,073 | 673 / 400 | $11.17 / -$16.78 | 17 |
| ens R size only (his rule on every trade) | $673 | $1,211 | 1 | 1,122 | 708 / 414 | $11.47 / -$17.99 | 13 |
| lgbm10 R may skip (his rule on every trade) | $1,068 | $1,005 | 0 | 952 | 606 / 346 | $12.86 / -$19.44 | 13 |
| gru R may skip (his rule on every trade) | $1,029 | $1,141 | 1 | 1,012 | 646 / 366 | $12.72 / -$19.64 | 13 |
| tabicl R size only (his rule on every trade) | $1,119 | $1,067 | 1 | 1,162 | 739 / 423 | $11.14 / -$16.83 | 13 |
| ridge R size only (his rule on every trade) | $1,164 | $1,299 | 1 | 1,131 | 716 / 415 | $12.32 / -$18.45 | 14 |
| lgbm10 R size only (his rule on every trade) | $1,057 | $983 | 0 | 1,114 | 708 / 406 | $11.63 / -$17.67 | 13 |
| base R may skip (his rule on every trade) | $735 | $1,032 | 1 | 886 | 584 / 302 | $12.89 / -$22.5 | 10 |
| gru R size only (his rule on every trade) | $954 | $1,160 | 1 | 1,139 | 720 / 419 | $11.8 / -$18.0 | 14 |
| base R size only (his rule on every trade) | $600 | $1,144 | 1 | 1,063 | 679 / 384 | $11.37 / -$18.55 | 12 |
| tabicl F may skip (BREAKS his rule on some trades) | $2,231 | $902 | 1 | 939 | 549 / 390 | $16.25 / -$17.15 | 57 |
| lgbm F may skip (BREAKS his rule on some trades) | $3,635 | $1,023 | 0 | 807 | 465 / 342 | $20.57 / -$17.34 | 56 |
| ens F size only (BREAKS his rule on some trades) | $2,667 | $1,094 | 0 | 1,100 | 635 / 465 | $17.49 / -$18.15 | 65 |
| gru F may skip (BREAKS his rule on some trades) | $1,994 | $1,184 | 0 | 992 | 591 / 401 | $17.2 / -$20.38 | 51 |
| lgbm20 F may skip (BREAKS his rule on some trades) | $2,204 | $1,139 | 0 | 750 | 426 / 324 | $17.18 / -$15.79 | 52 |
| lgbm F size only (BREAKS his rule on some trades) | $3,906 | $1,032 | 0 | 1,007 | 582 / 425 | $18.54 / -$16.19 | 62 |
| ridge F may skip (BREAKS his rule on some trades) | $2,619 | $1,031 | 0 | 965 | 559 / 406 | $20.66 / -$22.0 | 80 |
| tabicl F size only (BREAKS his rule on some trades) | $1,972 | $1,068 | 1 | 1,114 | 645 / 469 | $15.42 / -$17.0 | 62 |
| lgbm10 F may skip (BREAKS his rule on some trades) | $2,656 | $774 | 0 | 934 | 558 / 376 | $18.14 / -$19.85 | 47 |
| gru F size only (BREAKS his rule on some trades) | $1,922 | $1,200 | 0 | 1,120 | 667 / 453 | $15.66 / -$18.82 | 52 |
| base F may skip (BREAKS his rule on some trades) | $1,576 | $982 | 0 | 790 | 486 / 304 | $20.44 / -$27.5 | 42 |
| lgbm10 F size only (BREAKS his rule on some trades) | $2,577 | $808 | 0 | 1,100 | 663 / 437 | $15.87 / -$18.18 | 47 |
| ridge F size only (BREAKS his rule on some trades) | $2,278 | $1,138 | 0 | 1,125 | 642 / 483 | $18.34 / -$19.65 | 83 |
| lgbm20 F size only (BREAKS his rule on some trades) | $2,756 | $1,282 | 0 | 1,001 | 576 / 425 | $16.3 / -$15.61 | 64 |
| base F size only (BREAKS his rule on some trades) | $1,403 | $1,086 | 0 | 1,075 | 649 / 426 | $16.0 / -$21.08 | 44 |

## By year, double costs
| Version | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| lgbm20 R may skip (his rule on every trade) | -219 | -622 | 25 | 1,625 | -596 | -831 | -552 | -63 | -737 | 1,635 |
| ens F may skip (BREAKS his rule on some trades) | 521 | -984 | 284 | 1,998 | -1,265 | -355 | -558 | 220 | 436 | 2,141 |
| DEMO now (v2.6 brain + sizer) | -242 | -1,750 | 183 | 884 | -833 | -418 | -777 | -822 | 559 | 1,455 |
| His rule alone (A) | -308 | -1,110 | -52 | 304 | -822 | -937 | -733 | -672 | -380 | 527 |
| v2.2 alone (B) | 148 | -2,050 | -148 | 1,272 | -1,218 | 132 | -35 | -378 | 1,574 | 1,452 |
| Breakeven then own exit (C) | -467 | -1,385 | -256 | 1,433 | -682 | -685 | -664 | -359 | -115 | 756 |
| C + lock at 1.5R (D) | -371 | -1,291 | -196 | 1,046 | -837 | -589 | -777 | -359 | -58 | 884 |
| Setups' own exits, no breakeven (reference) | 386 | -2,644 | -123 | 2,641 | -1,222 | 419 | 161 | -147 | 915 | 1,092 |
| DEMO brain, small lots kept at 0.01 | -285 | -1,764 | 136 | 879 | -889 | -489 | -815 | -843 | 612 | 1,656 |
| DEMO before the clock fix of 25 Dec (hour read in UTC) | -370 | -1,977 | 274 | 1,176 | -1,167 | 153 | -760 | -832 | 1,408 | 1,500 |
| ens R may skip (his rule on every trade) | 219 | -657 | 405 | 1,170 | -1,105 | -496 | -947 | -104 | -315 | 849 |
| lgbm R may skip (his rule on every trade) | -239 | -402 | 517 | 1,442 | -1,145 | -594 | -960 | -614 | -341 | 861 |
| tabicl R may skip (his rule on every trade) | 214 | -893 | 288 | 1,110 | -1,109 | -758 | -662 | -53 | -262 | 1,268 |
| ridge R may skip (his rule on every trade) | 9 | -849 | 269 | 888 | -1,127 | -836 | -952 | -147 | -382 | 1,547 |
| lgbm20 R size only (his rule on every trade) | -359 | -937 | 37 | 1,551 | -806 | -1,167 | -675 | -351 | -307 | 2,091 |
| lgbm R size only (his rule on every trade) | -416 | -771 | 500 | 1,228 | -1,196 | -1,213 | -1,081 | -417 | -318 | 898 |
| ens R size only (his rule on every trade) | -37 | -938 | 284 | 1,070 | -1,255 | -1,096 | -1,025 | -456 | -421 | 859 |
| lgbm10 R may skip (his rule on every trade) | 161 | -923 | 266 | 986 | -819 | -1,082 | -507 | -866 | -129 | 981 |
| gru R may skip (his rule on every trade) | 32 | -486 | -223 | 1,078 | -1,000 | -733 | -1,267 | -513 | -370 | 1,164 |
| tabicl R size only (his rule on every trade) | -20 | -1,098 | 203 | 1,091 | -1,184 | -1,207 | -726 | -342 | -524 | 1,402 |
| ridge R size only (his rule on every trade) | -219 | -1,029 | 116 | 810 | -1,175 | -1,059 | -943 | -403 | -674 | 1,581 |
| lgbm10 R size only (his rule on every trade) | -86 | -1,151 | 263 | 767 | -882 | -1,400 | -593 | -755 | -124 | 935 |
| base R may skip (his rule on every trade) | 38 | -878 | 145 | 788 | -929 | -1,193 | -630 | -839 | -548 | 1,067 |
| gru R size only (his rule on every trade) | -98 | -867 | -241 | 1,010 | -1,066 | -1,063 | -1,118 | -769 | -474 | 1,166 |
| base R size only (his rule on every trade) | -220 | -1,168 | 113 | 748 | -1,077 | -1,184 | -735 | -992 | -698 | 1,047 |
| tabicl F may skip (BREAKS his rule on some trades) | 583 | -1,202 | 353 | 1,794 | -1,202 | -915 | -631 | 252 | -175 | 2,211 |
| lgbm F may skip (BREAKS his rule on some trades) | -129 | -881 | 409 | 2,178 | -1,046 | -621 | -705 | -268 | 1,410 | 2,060 |
| ens F size only (BREAKS his rule on some trades) | 253 | -1,309 | 156 | 1,902 | -1,410 | -1,022 | -577 | -17 | 342 | 2,107 |
| gru F may skip (BREAKS his rule on some trades) | 444 | -1,134 | -202 | 2,252 | -1,225 | -597 | -1,256 | -204 | 342 | 1,432 |
| lgbm20 F may skip (BREAKS his rule on some trades) | -151 | -1,498 | -18 | 1,079 | -734 | -273 | -217 | -7 | 525 | 1,525 |
| lgbm F size only (BREAKS his rule on some trades) | -250 | -1,192 | 291 | 2,078 | -1,115 | -1,202 | -911 | -520 | 1,523 | 2,174 |
| ridge F may skip (BREAKS his rule on some trades) | 273 | -1,330 | -43 | 1,114 | -1,381 | -675 | -987 | 275 | 532 | 1,897 |
| tabicl F size only (BREAKS his rule on some trades) | 348 | -1,409 | 220 | 1,749 | -1,258 | -1,211 | -725 | -359 | -535 | 2,287 |
| lgbm10 F may skip (BREAKS his rule on some trades) | -34 | -1,425 | 51 | 1,490 | -800 | -69 | -369 | -613 | 798 | 1,651 |
| gru F size only (BREAKS his rule on some trades) | 324 | -1,514 | -220 | 2,184 | -1,292 | -958 | -1,098 | -439 | 248 | 1,434 |
| base F may skip (BREAKS his rule on some trades) | 240 | -1,555 | 145 | 951 | -1,145 | -882 | -349 | -213 | 112 | 1,267 |
| lgbm10 F size only (BREAKS his rule on some trades) | -186 | -1,713 | 91 | 1,221 | -840 | -654 | -396 | -503 | 775 | 1,568 |
| ridge F size only (BREAKS his rule on some trades) | 71 | -1,510 | -242 | 1,040 | -1,443 | -1,080 | -721 | 59 | 228 | 1,832 |
| lgbm20 F size only (BREAKS his rule on some trades) | -173 | -1,725 | -156 | 965 | -979 | -245 | -388 | -386 | 861 | 1,688 |
| base F size only (BREAKS his rule on some trades) | 38 | -1,842 | 94 | 950 | -1,214 | -874 | -364 | -530 | -96 | 1,247 |

## Choice rule
| Version | Years better | Bootstrap | Beats shuffles | Deflated Sharpe | Failed checks |
|---|---|---|---|---|---|
| lgbm20 R may skip | 6 of 8 | 0.928 | not run | 0.01 | 1, 5 |
| ens F may skip | 7 of 8 | 0.998 | not run | 0.041 | 1, 5 |
| ens R may skip | 5 of 8 | 0.93 | not run | 0.007 | 1, 5 |
| lgbm R may skip | 5 of 8 | 0.874 | not run | 0.004 | 1, 4, 5 |
| tabicl R may skip | 6 of 8 | 0.894 | not run | 0.004 | 1, 4, 5 |
| ridge R may skip | 5 of 8 | 0.77 | not run | 0.001 | 1, 4, 5 |
| lgbm20 R size only | 5 of 8 | 0.758 | not run | 0.001 | 1, 4, 5 |
| lgbm R size only | 4 of 8 | 0.607 | not run | 0.001 | 1, 3, 4, 5 |
| ens R size only | 5 of 8 | 0.589 | not run | 0.0 | 1, 4, 5 |
| lgbm10 R may skip | 6 of 8 | 0.798 | not run | 0.001 | 1, 4, 5 |
| gru R may skip | 4 of 8 | 0.655 | not run | 0.001 | 1, 3, 4, 5 |
| tabicl R size only | 6 of 8 | 0.625 | not run | 0.001 | 1, 4, 5 |
| ridge R size only | 3 of 8 | 0.457 | not run | 0.0 | 1, 3, 4, 5 |
| lgbm10 R size only | 5 of 8 | 0.48 | not run | 0.0 | 1, 4, 5 |
| base R may skip | 3 of 8 | 0.583 | not run | 0.0 | 1, 3, 4, 5 |
| gru R size only | 4 of 8 | 0.366 | not run | 0.0 | 1, 3, 4, 5 |
| base R size only | 3 of 8 | 0.27 | not run | 0.0 | 1, 3, 4, 5 |
| tabicl F may skip | 6 of 8 | 0.975 | not run | 0.016 | 1, 5 |
| lgbm F may skip | 6 of 8 | 0.974 | not run | 0.016 | 1, 5 |
| ens F size only | 5 of 8 | 0.913 | not run | 0.006 | 1, 5 |
| gru F may skip | 4 of 8 | 0.881 | not run | 0.006 | 1, 3, 4, 5 |
| lgbm20 F may skip | 7 of 8 | 0.888 | not run | 0.005 | 1, 4, 5 |
| lgbm F size only | 4 of 8 | 0.755 | not run | 0.002 | 1, 3, 4, 5 |
| ridge F may skip | 4 of 8 | 0.782 | not run | 0.001 | 1, 3, 4, 5 |
| tabicl F size only | 6 of 8 | 0.802 | not run | 0.002 | 1, 4, 5 |
| lgbm10 F may skip | 7 of 8 | 0.982 | not run | 0.008 | 1, 5 |
| gru F size only | 4 of 8 | 0.694 | not run | 0.002 | 1, 3, 4, 5 |
| base F may skip | 5 of 8 | 0.821 | not run | 0.001 | 1, 4, 5 |
| lgbm10 F size only | 5 of 8 | 0.805 | not run | 0.002 | 1, 4, 5 |
| ridge F size only | 5 of 8 | 0.479 | not run | 0.0 | 1, 2, 4, 5 |
| lgbm20 F size only | 6 of 8 | 0.677 | not run | 0.001 | 1, 4, 5 |
| base F size only | 4 of 8 | 0.523 | not run | 0.0 | 1, 3, 4, 5 |

## Random entries
{'A': {'bot': -0.0485, 'random_mean': -0.0725, 'random_best': -0.0453, 'beats': 99, 'of': 100}, 'C': {'bot': -0.0168, 'random_mean': -0.0688, 'random_best': -0.0398, 'beats': 100, 'of': 100}, 'D': {'bot': -0.0218, 'random_mean': -0.0709, 'random_best': -0.0448, 'beats': 100, 'of': 100}, 'B': {'bot': 0.0156, 'random_mean': -0.0652, 'random_best': -0.0289, 'beats': 100, 'of': 100}, 'O': {'bot': 0.0376, 'random_mean': -0.0604, 'random_best': -0.0215, 'beats': 100, 'of': 100}}

## Ideas tested on their own
- day candle so far agrees | exit A | 2017-2024: {'trades': 5928, 'r': -0.0906, 'all_r': -0.1066, 'beats_random': 0.932}
- day candle so far agrees | exit A | 2025-2026: {'trades': 1367, 'r': 0.0192, 'all_r': 0.0231, 'beats_random': 0.472}
- day candle so far agrees | exit O | 2017-2024: {'trades': 5928, 'r': -0.0457, 'all_r': -0.0252, 'beats_random': 0.268}
- day candle so far agrees | exit O | 2025-2026: {'trades': 1367, 'r': 0.1086, 'all_r': 0.2789, 'beats_random': 0.046}
- yesterday's candle agrees | exit A | 2017-2024: {'trades': 6375, 'r': -0.1116, 'all_r': -0.1066, 'beats_random': 0.292}
- yesterday's candle agrees | exit A | 2025-2026: {'trades': 1519, 'r': 0.0905, 'all_r': 0.0231, 'beats_random': 0.998}
- yesterday's candle agrees | exit O | 2017-2024: {'trades': 6375, 'r': -0.0457, 'all_r': -0.0252, 'beats_random': 0.202}
- yesterday's candle agrees | exit O | 2025-2026: {'trades': 1519, 'r': 0.4313, 'all_r': 0.2789, 'beats_random': 0.958}
- London first hour agrees | exit A | 2017-2024: {'trades': 3794, 'r': -0.1001, 'all_r': -0.1066, 'beats_random': 0.692}
- London first hour agrees | exit A | 2025-2026: {'trades': 825, 'r': 0.0443, 'all_r': 0.0231, 'beats_random': 0.664}
- London first hour agrees | exit O | 2017-2024: {'trades': 3794, 'r': -0.0779, 'all_r': -0.0252, 'beats_random': 0.132}
- London first hour agrees | exit O | 2025-2026: {'trades': 825, 'r': 0.139, 'all_r': 0.2789, 'beats_random': 0.182}
- 2+ of the last 3 trades lost | exit A | 2017-2024: {'trades': 3445, 'r': -0.0913, 'all_r': -0.1066, 'beats_random': 0.786}
- 2+ of the last 3 trades lost | exit A | 2025-2026: {'trades': 766, 'r': 0.0787, 'all_r': 0.0231, 'beats_random': 0.844}
- 2+ of the last 3 trades lost | exit O | 2017-2024: {'trades': 3445, 'r': 0.0352, 'all_r': -0.0252, 'beats_random': 0.888}
- 2+ of the last 3 trades lost | exit O | 2025-2026: {'trades': 766, 'r': 0.5452, 'all_r': 0.2789, 'beats_random': 0.942}
- 0 of the last 3 trades lost | exit A | 2017-2024: {'trades': 2738, 'r': -0.1279, 'all_r': -0.1066, 'beats_random': 0.144}
- 0 of the last 3 trades lost | exit A | 2025-2026: {'trades': 709, 'r': 0.0419, 'all_r': 0.0231, 'beats_random': 0.612}
- 0 of the last 3 trades lost | exit O | 2017-2024: {'trades': 2738, 'r': -0.07, 'all_r': -0.0252, 'beats_random': 0.208}
- 0 of the last 3 trades lost | exit O | 2025-2026: {'trades': 709, 'r': -0.0127, 'all_r': 0.2789, 'beats_random': 0.03}
- same setup's last trade won | exit A | 2017-2024: {'trades': 5660, 'r': -0.1225, 'all_r': -0.1066, 'beats_random': 0.068}
- same setup's last trade won | exit A | 2025-2026: {'trades': 1448, 'r': 0.0758, 'all_r': 0.0231, 'beats_random': 0.972}
- same setup's last trade won | exit O | 2017-2024: {'trades': 5660, 'r': -0.0577, 'all_r': -0.0252, 'beats_random': 0.164}
- same setup's last trade won | exit O | 2025-2026: {'trades': 1448, 'r': 0.0978, 'all_r': 0.2789, 'beats_random': 0.02}

## If trades in profit were closed on Fridays at 22:00 server
- lgbm20 R may skip: 2017-2024 -$1,743, 2025-2026 $662
- ens F may skip: 2017-2024 -$724, 2025-2026 $1,790
- DEMO now (v2.6 brain + sizer): 2017-2024 -$4,223, 2025-2026 $1,604
- His rule alone (A): 2017-2024 -$4,283, 2025-2026 $161
- v2.2 alone (B): 2017-2024 -$2,654, 2025-2026 $1,895
