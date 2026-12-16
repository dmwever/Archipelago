// Throwaway probe for "Verify Difficulty Level condition direction in game".
// Deployed as the XsTesting rig's Test.xs; writes default1.xsdat every second. Decode with
//   kit xsdat decode --types <see build_probe.py TYPES> --text
// Trigger variables 0..15 are set to 1 by the probe triggers (see build_probe.py).

const int NV = 16;
const int NU = 6;
const int TECH_LOOM = 22;
const int TECH_MURDER_HOLES = 322;

// Unit ids of the six P2 Watch Towers, patched in by build_probe.py.
const int U0 = -1;
const int U1 = -1;
const int U2 = -1;
const int U3 = -1;
const int U4 = -1;
const int U5 = -1;

int firstSeen = -1;
int mainTime = -1;
int mainDifficulty = -99;
int mainLoom = -99;
int mainMurder = -99;
float mainResearch = -99.0;
int mainVar14 = -99;
int mainVar15 = -99;
int writes = 0;

int unitId(int i = 0) {
    if (i == 0) { return (U0); }
    if (i == 1) { return (U1); }
    if (i == 2) { return (U2); }
    if (i == 3) { return (U3); }
    if (i == 4) { return (U4); }
    return (U5);
}

void probeWrite() {
    int now = xsGetGameTime();
    for (i = 0; < NV) {
        if (xsTriggerVariable(i) != 0 && xsArrayGetInt(firstSeen, i) < 0) {
            xsArraySetInt(firstSeen, i, now);
        }
    }
    writes = writes + 1;
    xsCreateFile(false);
    xsWriteInt(20261113);
    xsWriteInt(1);
    xsWriteInt(writes);
    xsWriteInt(mainTime);
    xsWriteInt(mainDifficulty);
    xsWriteInt(mainLoom);
    xsWriteInt(mainMurder);
    xsWriteFloat(mainResearch);
    xsWriteInt(mainVar14);
    xsWriteInt(mainVar15);
    xsWriteInt(now);
    xsWriteInt(xsGetDifficulty());
    xsWriteInt(xsGetTechState(TECH_LOOM, 1));
    xsWriteInt(xsGetTechState(TECH_MURDER_HOLES, 1));
    xsWriteFloat(xsPlayerAttribute(1, cAttributeResearchCount));
    for (i = 0; < NV) {
        xsWriteInt(xsTriggerVariable(i));
        xsWriteInt(xsArrayGetInt(firstSeen, i));
    }
    for (i = 0; < NU) {
        int u = unitId(i);
        xsWriteInt(u);
        xsWriteInt(xsGetUnitOwner(u));
        xsWriteFloat(xsGetUnitHitpoints(u));
    }
    xsWriteInt(424242);
    xsCloseFile();
}

void main() {
    firstSeen = xsArrayCreateInt(NV, -1, "probe-first-seen");
    mainTime = xsGetGameTime();
    mainDifficulty = xsGetDifficulty();
    mainLoom = xsGetTechState(TECH_LOOM, 1);
    mainMurder = xsGetTechState(TECH_MURDER_HOLES, 1);
    mainResearch = xsPlayerAttribute(1, cAttributeResearchCount);
    mainVar14 = xsTriggerVariable(14);
    mainVar15 = xsTriggerVariable(15);
    // HP-test towers (U0..U2) start at 50 HP so a +100 effect is visible under the max-HP cap.
    for (i = 0; < 3) {
        xsSetUnitHitpoints(unitId(i), 50.0);
    }
    probeWrite();
    xsChatData("Difficulty probe running: xsGetDifficulty() = " + mainDifficulty);
}

rule ProbeWrite
    active
    minInterval 1
    maxInterval 1
{
    probeWrite();
}
