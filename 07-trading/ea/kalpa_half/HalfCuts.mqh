// HalfCuts.mqh - the limits of the half-hour brain for 2027. Written by ea/mql_check/half_check.py from the test's own output. Do not edit by hand.
const int    HF_ASKED[] = {10, 15, 20, 30};
const double HF_CUT[]   = {0.691071, 0.678159, 0.665994, 0.634628};      // least chance to end above zero
const double HF_LOW[]   = {0.097167, 0.091334, 0.086007, 0.076414};      // expected result from which the lot is 1x
const double HF_HIGH[]  = {0.209041, 0.203830, 0.194772, 0.179054};      // and 1.5x
#define HF_TREND_MEAN -1.237846701e-05
#define HF_TREND_SD   0.0006208841577
