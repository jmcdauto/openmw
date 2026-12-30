# Install + copied-save proof (minimal clicks, side-by-side only)
Never overwrite Jack's install. Rollback = delete the copy folder.
1. Download the single `openmw-ie-*` artifact, unzip once.
2. Duplicate Jack's OpenMW install folder (copy/paste), name it `OpenMW-IE-test`.
3. Artifact is flat: copy `openmw.exe`, `*.dll`, `osgPlugins-*` into it, replace all. Verify with hashes-all.txt (PowerShell Get-FileHash). Remove stale osgPlugins-*/DLLs not in hashes-all.txt first.
   Keep `hashes.txt`/`CI-ID.txt`/`openmw.pdb` in that folder for diagnosis.
4. Copy (not move) a save; launch the copy with isolated config/user-data
   dirs so the real profile is untouched. Record CI-ID + save/cfg hashes.
5. Proof order, count conserved after each, screenshot/log on any fail:
   container take/put, partial stack, capacity-full refusal, take-all;
   companion give/take + profit once, equipped refused;
   ground drop + pickup; click-place and press-drag-release;
   Esc/mode-exit cancel returns to original (no take);
   barter unchanged (no doll, plain names, invest), pickpocket refused;
   doll in IE container/companion: exact vanilla look, head/foot/weapon
   click = visual slot, consumable decrements once, resize keeps UV;
   bound item refused everywhere; save/reload after, no dup/loss.
6. Any fail: stop, keep openmw.log + CI-ID + hashes, report exact step.

Save matrix (copied save only, never original): vanilla save loads in test exe, save-as-copy, reload; test-saved copy back in vanilla exe OR record one-way; bridge/IE on vs off; missing/reordered content = stop, restore load order. Record ordered content= list + IE/bridge position, cfg/save hashes before+after (real profile must be unchanged).
Exact launch: openmw.exe --config <test-config-dir> --user-data <test-user-data-dir> (dirs inside the copy, derived from a copy of Jack cfg preserving data=/content= order).
Controller rows: pad model/mapping recorded; container/companion/barter navigation, hold+stick/D-pad drag equivalent, cancel button = Esc-cancel returns original, doll pick, disconnect/reconnect mid-drag, mouse<->pad switch, bindings preserved in isolated config. No pass criteria met = not controller-proven.
SSH route (Pliebus side, design): preflight host-key/key-auth/allowlisted paths/disk/no running exe, dry-run idempotent script, staging-only transfer, zip+hash verify, fresh OpenMW-IE-test-<runid>, rollback manifest of created paths, rollback deletes only manifest paths after marker check, original hashes verified unchanged.
