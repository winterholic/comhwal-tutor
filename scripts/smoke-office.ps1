# Explicit developer opt-in. Synthetic fixtures only. No learner files, no Claude.
[CmdletBinding()]
param([ValidateSet('Excel','Access','Both')][string]$Component='Both')
$ErrorActionPreference='Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Windows Office smoke requires Windows.' }
function Release-Com($obj) {
    if ($null -ne $obj -and [Runtime.InteropServices.Marshal]::IsComObject($obj)) {
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($obj)
    }
}
function Test-Excel {
    $app=$null; $books=$null; $book=$null; $sheets=$null; $ws=$null
    $pivots=$null; $cache=$null; $pivot=$null; $fields=$null; $field=$null; $valueField=$null; $dataField=$null; $target=$null; $cell=$null; $range=$null
    try {
        $app=New-Object -ComObject Excel.Application
        $app.DisplayAlerts=$false
        $app.EnableEvents=$false
        $app.AutomationSecurity=3
        $books=$app.Workbooks
        $book=$books.Add()
        $sheets=$book.Worksheets
        $ws=$sheets.Item(1)
        $ws.Name='Synthetic'
        $data=@(@('Region','Sales'),@('A',10),@('B',20),@('A',30))
        for ($r=0;$r -lt 4;$r++) {
            for ($c=0;$c -lt 2;$c++) {
                $cell=$ws.Cells.Item(($r+1),($c+1))
                try { $cell.Value2=$data[$r][$c] } finally { Release-Com $cell; $cell=$null }
            }
        }
        $range=$ws.Range('D1')
        $range.Formula='=SUM(B2:B4)'
        $app.Calculate()
        $formulaPass=([double]$range.Value2 -eq 60)
        Release-Com $range; $range=$null
        $pivots=$book.PivotCaches()
        # xlDatabase=1; R1C1 source string avoids implicit active sheet.
        $cache=$pivots.Create(1,'Synthetic!R1C1:R4C2')
        $target=$ws.Range('F1')
        $pivot=$cache.CreatePivotTable($target,'TutorSmokePivot')
        $fields=$pivot.PivotFields()
        $field=$fields.Item('Region')
        $field.Orientation=1
        $valueField=$fields.Item('Sales')
        # xlSum=-4157
        $dataField=$pivot.AddDataField($valueField,'TotalSales',-4157)
        [void]$pivot.RefreshTable()
        # Validate both individual group totals (not just grand total).
        $a=$pivot.GetPivotData('TotalSales','Region','A')
        $b=$pivot.GetPivotData('TotalSales','Region','B')
        try { $pivotPass=([double]$a.Value2 -eq 40 -and [double]$b.Value2 -eq 20) }
        finally { Release-Com $a; Release-Com $b }
        return @{component='excel';status= $(if($formulaPass -and $pivotPass){'pass'}else{'fail'}); version=[string]$app.Version; formula=$formulaPass; pivot=$pivotPass}
    } catch {
        return @{component='excel';status='error';error_type=$_.Exception.GetType().Name;message=$_.Exception.Message}
    } finally {
        foreach ($obj in @($cell,$range,$dataField,$valueField,$field,$fields,$pivot,$target,$cache,$pivots,$ws,$sheets)) { Release-Com $obj }
        if ($null -ne $book) { try { $book.Close($false) } catch {}; Release-Com $book }
        Release-Com $books
        if ($null -ne $app) { try { $app.Quit() } catch {}; Release-Com $app }
    }
}
function Test-Access {
    $engine=$null; $db=$null; $rs=$null; $query=$null; $fields=$null; $field=$null
    $dir=Join-Path ([IO.Path]::GetTempPath()) ('comhwal-office-smoke-'+[Guid]::NewGuid().ToString('N'))
    $null=New-Item -ItemType Directory -Path $dir
    $path=Join-Path $dir 'synthetic.accdb'
    try {
        # DAO only, no Access UI or user database. dbVersion120 = 128.
        $engine=New-Object -ComObject DAO.DBEngine.120
        $db=$engine.CreateDatabase($path,';LANGID=0x0409;CP=1252;COUNTRY=0',128)
        $db.Execute('CREATE TABLE Students (StudentID LONG CONSTRAINT PK_Students PRIMARY KEY, ClassCode TEXT(8))',128)
        $db.Execute('CREATE TABLE Scores (StudentID LONG CONSTRAINT PK_Scores PRIMARY KEY, Score LONG)',128)
        $db.Execute("INSERT INTO Students VALUES (1,'A')",128)
        $db.Execute("INSERT INTO Students VALUES (2,'A')",128)
        $db.Execute("INSERT INTO Students VALUES (3,'B')",128)
        $db.Execute('INSERT INTO Scores VALUES (1,80)',128)
        $db.Execute('INSERT INTO Scores VALUES (2,60)',128)
        $db.Execute('INSERT INTO Scores VALUES (3,90)',128)
        $query=$db.CreateQueryDef('TutorSmokeQuery','SELECT Students.ClassCode, SUM(Scores.Score) AS TotalScore FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID GROUP BY Students.ClassCode ORDER BY Students.ClassCode')
        $rs=$query.OpenRecordset(4) # dbOpenSnapshot
        $rows=@()
        while (-not $rs.EOF) {
            $fields=$rs.Fields
            $f1=$fields.Item(0); $f2=$fields.Item(1)
            try { $rows+= ,@([string]$f1.Value,[int]$f2.Value) } finally { Release-Com $f1; Release-Com $f2; Release-Com $fields; $fields=$null }
            $rs.MoveNext()
        }
        $ok=($rows.Count -eq 2 -and $rows[0][0] -eq 'A' -and $rows[0][1] -eq 140 -and $rows[1][0] -eq 'B' -and $rows[1][1] -eq 90)
        return @{component='access-dao';status=$(if($ok){'pass'}else{'fail'}); version=[string]$engine.Version; query=$ok; native_ui_verified=$false}
    } catch {
        return @{component='access-dao';status='error';error_type=$_.Exception.GetType().Name;message=$_.Exception.Message}
    } finally {
        Release-Com $fields
        if ($null -ne $rs) { try { $rs.Close() } catch {}; Release-Com $rs }
        if ($null -ne $query) { try { $query.Close() } catch {}; Release-Com $query }
        if ($null -ne $db) { try { $db.Close() } catch {}; Release-Com $db }
        Release-Com $engine
        try { Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction Stop } catch { Write-Warning 'Temporary fixture cleanup failed; inspect temp directory.' }
    }
}
$results=@()
if ($Component -in @('Excel','Both')) { $results+=Test-Excel }
if ($Component -in @('Access','Both')) { $results+=Test-Access }
$report=@{schema=1;kind='synthetic-office-smoke';utc=[DateTime]::UtcNow.ToString('o');components=$results;student_submission_verified=$false;claude_verified=$false}
$report | ConvertTo-Json -Depth 8
if (@($results | Where-Object {$_.status -ne 'pass'}).Count -gt 0) { exit 1 }
