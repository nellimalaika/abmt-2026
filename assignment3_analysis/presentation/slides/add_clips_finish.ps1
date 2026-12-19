$ErrorActionPreference = 'Stop'
$d = 'C:\Users\hatim\AppData\Local\Temp\claude\s\265772207606\scratchpad\deck'
$pp = New-Object -ComObject PowerPoint.Application
$pres = $pp.Presentations.Open("$d\deck_raw.pptx", 0, 0, 0)
foreach ($s in $pres.Slides) {
  foreach ($sh in @($s.Shapes)) {
    if (($sh.Name -eq '!!vW' -or $sh.Name -eq '!!vF') -and $sh.Left -ge 0 -and $sh.Left -lt 960 -and $sh.Type -eq 16) {
      $e = $s.TimeLine.MainSequence.AddEffect($sh, 83, 0, 1)
      "slide $($s.SlideIndex): $($sh.Name) effect $($e.EffectType) trigger $($e.Timing.TriggerType) media $($sh.MediaFormat.Length) ms"
    }
  }
}
if (Test-Path "$d\deck_final.pptx") { Remove-Item "$d\deck_final.pptx" }
$pres.SaveAs("$d\deck_final.pptx")
if (Test-Path "$d\png2") { Remove-Item -Recurse -Force "$d\png2" }
New-Item -ItemType Directory -Force "$d\png2" | Out-Null
foreach ($s in $pres.Slides) { $s.Export(("$d\png2\s{0:D2}.png" -f $s.SlideIndex), 'PNG', 1600, 900) }
foreach ($s in $pres.Slides) { "slide $($s.SlideIndex): transition $($s.SlideShowTransition.EntryEffect), shapes $($s.Shapes.Count), clicks $($s.TimeLine.MainSequence.Count)" }
$pres.Close(); $pp.Quit()
