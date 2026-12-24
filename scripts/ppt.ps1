# Render a .pptx with the local PowerPoint and measure its text. Windows + PowerPoint only.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File ppt.ps1 -Pptx deck.pptx -Out dir
# Writes dir\pNN.png, dir\deck.pdf and dir\measure.json. The deck is opened read-only.
param([Parameter(Mandatory = $true)][string]$Pptx, [Parameter(Mandatory = $true)][string]$Out, [int]$Width = 1920)
$ErrorActionPreference = 'Stop'
$file = (Resolve-Path -LiteralPath $Pptx).Path
New-Item -ItemType Directory -Force $Out | Out-Null
$dir = (Resolve-Path -LiteralPath $Out).Path
$rows = New-Object System.Collections.ArrayList

function Measure-Shape($shape, [int]$page) {
    if ($shape.Type -eq 6) { foreach ($s in $shape.GroupItems) { Measure-Shape $s $page }; return }
    if ($shape.HasTable) {
        foreach ($r in 1..$shape.Table.Rows.Count) { foreach ($c in 1..$shape.Table.Columns.Count) {
            $t = $shape.Table.Cell($r, $c).Shape.TextFrame.TextRange
            if ($t.Text.Trim()) { Add-Row $shape $t $page 'table' } } }
        return
    }
    if (-not $shape.HasTextFrame) { return }
    $t = $shape.TextFrame.TextRange
    if ($t.Text.Trim()) { Add-Row $shape $t $page 'text' }
}

function Add-Row($shape, $t, [int]$page, [string]$kind) {
    $min = 999; $max = 0
    foreach ($r in $t.Runs()) { if ($r.Text.Trim()) { if ($r.Font.Size -lt $min) { $min = $r.Font.Size }; if ($r.Font.Size -gt $max) { $max = $r.Font.Size } } }
    [void]$rows.Add([ordered]@{ page = $page; kind = $kind; name = $shape.Name; text = $t.Text; min = $min; max = $max
        font = $t.Font.Name; fontCJK = $t.Font.NameFarEast; bold = $t.Font.Bold
        x = $shape.Left; y = $shape.Top; w = $shape.Width; h = $shape.Height
        tx = $t.BoundLeft; ty = $t.BoundTop; tw = $t.BoundWidth; th = $t.BoundHeight })
}

$app = New-Object -ComObject PowerPoint.Application
$before = $app.Presentations.Count      # leave PowerPoint running if the user already has decks open
$deck = $null
try {
    $deck = $app.Presentations.Open($file, -1, 0, 0)
    $W = $deck.PageSetup.SlideWidth; $H = $deck.PageSetup.SlideHeight
    $px = [int]($Width * $H / $W)
    $notes = @()
    foreach ($s in $deck.Slides) {
        $s.Export((Join-Path $dir ('p{0:d2}.png' -f $s.SlideIndex)), 'PNG', $Width, $px)
        foreach ($sh in $s.Shapes) { Measure-Shape $sh $s.SlideIndex }
        $n = ''
        foreach ($sh in $s.NotesPage.Shapes) { if ($sh.Type -eq 14 -and $sh.PlaceholderFormat.Type -eq 2) { $n = $sh.TextFrame.TextRange.Text } }
        $notes += $n
    }
    $deck.SaveCopyAs((Join-Path $dir 'deck.pdf'), 32)
    $json = [ordered]@{ width = $W; height = $H; pages = $deck.Slides.Count; notes = $notes; rows = $rows } | ConvertTo-Json -Depth 5
    [IO.File]::WriteAllText((Join-Path $dir 'measure.json'), $json, (New-Object Text.UTF8Encoding $false))
}
finally {
    if ($deck) { $deck.Close() }
    if ($before -eq 0) { $app.Quit() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
