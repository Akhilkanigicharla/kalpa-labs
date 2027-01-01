// OneSetups.mqh - Kalpa Labs b7, A659: where the running bot's 33 setups go in. This file holds empty places for the C++ check; build_one.py writes the real one before MetaEditor compiles.
#define ONE_WITH_SETUPS false
bool SetupMay(const int i);
int  SetupsInit() { return INIT_SUCCEEDED; }
void SetupsTick() { }
void SetupsTimer() { }
void SetupsEnd(const int reason) { }
