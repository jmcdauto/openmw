# Legacy install + proof rev174 conclusive-fix (not applicable to PR #3 extraction)
The steps and patch hash below refer to the prior rev174 packet. The PR #3
NO-MERGE candidate is compile-probe only; do not install or activate it.
Never overwrite Jack's install. Rollback = delete copy folder, restore ff28ba66 build 53034060859 + Lua d32853a3 + recorded settings.
1. Download single `openmw-ie-<run_id>-<attempt>` artifact, unzip once.
   CI-ID.txt must show openmw_rev f5641620fc052991563a42dc4b79923d0ebf1097
   and patch_sha256 3f8500199c53e8bd68318e413cc54ae7a73dcb382422120bf357a91c47596622.
   Mismatch = stop, report exact, do not install.
2. Duplicate Jack's OpenMW folder as `OpenMW-IE-test-<run_id>`.
   Copy flat artifact openmw.exe/*.dll/osgPlugins-* in, replace all;
   remove stale DLLs/osgPlugins not in hashes-all.txt first.
   Keep CI-ID.txt/hashes*.txt/openmw.pdb for diagnosis.
3. Keep IE Lua d32853a3. Packages none activated; test 00+one only after engine rows.
4. Copied save, isolated --config/--user-data inside copy.
   Rows stop first FAIL: regression icons/held drop-only/sort press/book fit90 exact counts;
   probes 10-15 caps/fns log; registry cut rows vanillaItemFilter/audioSound/fog/weather/magic
   status=cut and gate refuses them (never call cut functions); getMapState markerCount;
   journal SURFACE id Journal; 21 Ctrl+Shift+T status probeOk=false probeReason=invalid-args, ledger discrepancy 0, Ctrl+Shift+Y replay moves nothing; 16/18/19/20 Ctrl+Shift key rows per TEST-README;
   openCountDialog choose exact callback once; startDrag allowEquipped player exact count + unequipped=true, cancel returns;
   controller state/cycle; getUiModeState stack; world getWeatherState/getActorInfo.
STOP first count/gold/profit/bounty mismatch +-1, duplication/vanishing, crash, stranded icon, wrong crime; exact row+log, no retry.
Compile/Lua/Jack untested until this proof passes.
