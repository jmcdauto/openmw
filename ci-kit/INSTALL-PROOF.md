# Install + proof rev171 (side-by-side, copied save only)
Never overwrite Jack's install. Rollback = delete copy folder,
restore Run14 + 24d983ea Lua tree + recorded settings.
1. Download single `openmw-ie-<run_id>-<attempt>` artifact, unzip once.
   CI-ID.txt must show openmw_rev f5641620fc052991563a42dc4b79923d0ebf1097
   and patch_sha256 93420a9080f7eccd491140701c414f821aa293d46c2be823bc219359877149f2.
   Mismatch = stop, report exact, do not install.
2. Duplicate Jack's OpenMW folder as `OpenMW-IE-test-<run_id>`.
   Copy flat artifact openmw.exe/*.dll/osgPlugins-* in, replace all;
   remove stale DLLs/osgPlugins not in hashes-all.txt first.
   Keep CI-ID.txt/hashes*.txt/openmw.pdb for diagnosis.
3. Install Lua bundle/scripts/ from ie-rev171-vanilla-rects.zip bundle/ (see REPORT hashes) over the 24d983ea test tree in the copy only.
4. Settings (record originals first): remove `inventory barter x = 2`
   from settings.cfg [Windows] or restore recorded onscreen value,
   else vanilla inventory stays offscreen in Barter. No [GUI] scaling
   change needed for rev171 book fit; restore original if unwanted.
5. Copied save, isolated --config/--user-data inside copy.
   Acceptance ~18 clicks per REPORT.md: vanilla item/empty-cell/title clicks refused, book beside plain+Alt pickup, non-book beside pickup, chest-to-vanilla, ground drop, barter sell sound/buy Offer;
   container Alt vanilla->container exact + IE pane back, Ctrl=1
   Shift=all; companion Alt exact/auto-equip; barter vanilla
   inventory+doll left, IE Trade right, sell 1 + buy 1 + Offer
   gold/items exact once, Alt sell registers never drops;
   book/journal opens, Take+Close on-screen, Take +1 exact,
   Alt world book instant +1 with pickup log recordId.
STOP first count/gold/profit/bounty mismatch or missing log line;
exact lines + journal recordId inline, no retry.
Lua/C++/CI/Jack untested until this proof passes.
