/-
  mst-oracle: reads a graph and a candidate tree on stdin, one edge "a b w" per line,
  the two separated by a line "---". Prints {"ok": true} or {"ok": false, "reason": ...}.
-/
import Mst.Oracle

open Mst

partial def readLines (s : IO.FS.Stream) (acc : Array String) : IO (Array String) := do
  let line ← s.getLine
  if line.isEmpty then return acc else readLines s (acc.push (line.replace "\n" ""))

def main : IO UInt32 := do
  let lines := (← readLines (← IO.getStdin) #[]).toList.filter (fun l => l.any (· != ' '))
  let gLines := lines.takeWhile (· ≠ "---")
  let tLines := (lines.dropWhile (· ≠ "---")).drop 1
  match gLines.mapM parseEdge, tLines.mapM parseEdge with
  | some g, some t =>
    match checkMst g t with
    | .ok () => IO.println "{\"ok\": true}"; return 0
    | .error msg => IO.println s!"\{\"ok\": false, \"reason\": \"{msg}\"}"; return 1
  | _, _ => IO.eprintln "mst-oracle: cannot parse the input"; return 2
