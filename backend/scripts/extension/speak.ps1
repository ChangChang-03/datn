param([Parameter(Mandatory=$true)][string]$Plan)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    foreach ($entry in (Get-Content -Raw -Encoding UTF8 -LiteralPath $Plan | ConvertFrom-Json)) {
        $voice.SelectVoice(@('Microsoft Zira Desktop','Microsoft David Desktop')[$entry.speaker])
        $voice.Rate = $entry.rate
        $voice.SetOutputToWaveFile($entry.path)
        $voice.Speak($entry.line)
        $voice.SetOutputToNull()
    }
} finally {
    $voice.Dispose()
}
