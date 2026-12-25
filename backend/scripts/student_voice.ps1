param([string]$ScriptFile="scripts/student_voice.txt", [string]$Destination="data/student-catalog/narration")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$dir = New-Item -ItemType Directory -Force -Path $Destination
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
  foreach ($line in Get-Content -Encoding UTF8 -LiteralPath $ScriptFile) {
    if (!$line.Trim()) { continue }
    $fields=$line.Split('|')
    if ($fields.Length -ne 6) { throw $fields[0] }
    foreach ($index in 1..4) {
      $out = Join-Path $dir.FullName ($fields[0] + '-' + $index + '.wav')
      $voice.SelectVoice(@('Microsoft Zira Desktop','Microsoft David Desktop')[$index % 2])
      $voice.Rate = -1
      $voice.SetOutputToWaveFile($out)
      $voice.Speak($fields[$index])
      $voice.SetOutputToNull()
    }
  }
} finally { $voice.Dispose() }
(Get-ChildItem $dir.FullName -Filter '*.wav').Count