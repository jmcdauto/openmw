# Install + proof rev172 exhaustive API successor (side-by-side, copied save only)
Never overwrite Jack's install. Rollback = delete copy folder, restore ff28ba66 build 53034060859 + Lua d32853a3 + recorded settings.
1. Download single `openmw-ie-<run_id>-<attempt>` artifact, unzip once.
   CI-ID.txt must show openmw_rev f5641620fc052991563a42dc4b79923d0ebf1097
   and patch_sha256 a3cd16bf56543b6230bad38a04f425b61fdc085cdc85befd2b3a6af679cf2cf6.
   Mismatch = stop, report exact, do not install.
2. Duplicate Jack's OpenMW folder as `OpenMW-IE-test-<run_id>`.
   Copy flat artifact openmw.exe/*.dll/osgPlugins-* in, replace all;
   remove stale DLLs/osgPlugins not in hashes-all.txt first.
   Keep CI-ID.txt/hashes*.txt/openmw.pdb for diagnosis.
3. Keep IE Lua d32853a3. Packages none activated; test 00+one only after engine rows.
4. Copied save, isolated --config/--user-data inside copy.
   Rows stop first FAIL: regression icons/held drop-only/sort press/book fit90 exact counts;
   probes 10-15 caps/fns log; setVanillaItemFilter name search echo/itemCount then clear nameFilter='';
   toggleFogOfWar twice back; getMapState markerCount; journal SURFACE id Journal;
   openCountDialog choose exact callback once; startDrag allowEquipped player exact count + unequipped=true, cancel returns;
   controller state/cycle; getUiModeState stack; world getWeatherState/getActorInfo.
STOP first count/gold/profit/bounty mismatch +-1, duplication/vanishing, crash, stranded icon, wrong crime; exact row+log, no retry.
Compile/Lua/Jack untested until this proof passes.
