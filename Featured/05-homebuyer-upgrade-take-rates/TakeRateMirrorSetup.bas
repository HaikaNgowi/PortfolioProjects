Attribute VB_Name = "TakeRateMirror"
Option Explicit

' One-time setup for a copy of the supplied fictional workbook.
' No external connections, network calls or security-setting changes.
' The original .xlsx remains your static backup.

Public Sub InstallTakeRateQueries()
    Dim wb As Workbook, folder As String, f As Integer, entry As String, parts As Variant
    Dim q As WorkbookQuery, count As Long, opened As Boolean
    On Error GoTo Failed
    Set wb = ThisWorkbook
    If Not IsMirror(wb) Then Err.Raise vbObjectError + 100, , "Open a copy of the supplied mirrored workbook, not the original employer workbook."
    folder = ResolveFolder(wb)
    If Len(folder) = 0 Then Exit Sub
    If Len(Dir(folder & "query_manifest.txt")) = 0 Then Err.Raise vbObjectError + 101, , "Extract the whole ZIP and keep the query_manifest and queries folder next to this Excel workbook."
    f = FreeFile
    Open folder & "query_manifest.txt" For Input As #f
    opened = True
    Do Until EOF(f)
        Line Input #f, entry
        If Len(Trim$(entry)) > 0 Then
            parts = Split(entry, "|")
            If UBound(parts) <> 1 Then Err.Raise vbObjectError + 102, , "Malformed query manifest."
            Set q = Nothing
            On Error Resume Next
            Set q = wb.Queries(CStr(parts(0)))
            On Error GoTo Failed
            If q Is Nothing Then
                Set q = wb.Queries.Add(Name:=CStr(parts(0)), Formula:=ReadText(folder & "queries" & Application.PathSeparator & CStr(parts(1))))
                count = count + 1
            End If
        End If
    Loop
    Close #f
    opened = False
    MsgBox count & " new queries installed. Go to Data > Queries & Connections to inspect them. Run LoadMirrorReports next.", vbInformation, "Take-rate mirror"
    Exit Sub
Failed:
    If opened Then Close #f
    MsgBox "Setup stopped: " & Err.Description, vbExclamation, "Take-rate mirror"
End Sub

Public Sub LoadMirrorReports()
    Dim wb As Workbook, stage As String
    On Error GoTo Failed
    Set wb = ThisWorkbook
    If Not IsMirror(wb) Then Err.Raise vbObjectError + 103, , "This macro is only for the supplied mirrored workbook."
    If wb.Queries.Count < 23 Then Err.Raise vbObjectError + 104, , "Run InstallTakeRateQueries first."
    ' Bind native Excel query tables in the report tabs. The archived .xlsx retains all original preview output.
    stage = "CounterTops": BindReport wb, stage, "CounterTops", "LiveCounterTops"
    stage = "Model Data": BindReport wb, stage, "ClassifiedModelData", "LiveModelData"
    stage = "LotFlows": BindReport wb, stage, "LotFlows", "LiveLotFlows"
    stage = "MainData": BindReport wb, stage, "MainData1", "LiveMainData"
    stage = "Community Report": BindReport wb, stage, "Community Report", "LiveCommunityReport"
    stage = "Regions Report": BindReport wb, stage, "Regions Report", "LiveRegionsReport"
    stage = "Overall Upgrades": BindReport wb, stage, "Overall Upgrades", "LiveOverallUpgrades"
    stage = "Region Upgrades Summary": BindReport wb, stage, "Region Upgrades Summary", "LiveRegionUpgrades"
    stage = "Community Upgrades": BindReport wb, stage, "Community Upgrades", "LiveCommunityUpgrades"
    Application.CalculateUntilAsyncQueriesDone
    MsgBox "Report tables loaded. Compare the counts in the checks folder. To replace the static summary sheets with live PivotTables, run CreateMirrorPivots.", vbInformation
    Exit Sub
Failed:
    MsgBox "Load stopped at " & stage & ": " & Err.Description & vbCrLf & "The queries and static .xlsx remain available. Do not change security settings.", vbExclamation
End Sub

Private Sub BindReport(ByVal wb As Workbook, ByVal sheetName As String, ByVal queryName As String, ByVal tableName As String)
    Dim ws As Worksheet, lo As ListObject, conn As String, n As Long
    Set ws = wb.Worksheets(sheetName)
    On Error Resume Next
    Set lo = ws.ListObjects(tableName)
    On Error GoTo 0
    If Not lo Is Nothing Then
        lo.QueryTable.Refresh BackgroundQuery:=False
        Exit Sub
    End If
    For n = ws.ListObjects.Count To 1 Step -1
        ws.ListObjects(n).Unlist
    Next n
    ws.Cells.ClearContents
    conn = "OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=" & queryName & ";Extended Properties=" & Chr(34) & Chr(34)
    Set lo = ws.ListObjects.Add(SourceType:=xlSrcExternal, Source:=Array(conn), Destination:=ws.Range("A1"))
    lo.Name = tableName
    With lo.QueryTable
        .CommandType = xlCmdSql
        .CommandText = Array("SELECT * FROM [" & queryName & "]")
        .BackgroundQuery = False
        .Refresh BackgroundQuery:=False
    End With
    lo.TableStyle = "TableStyleMedium2"
    FormatReportNumbers lo
End Sub

Private Sub FormatReportNumbers(ByVal lo As ListObject)
    Dim col As ListColumn
    For Each col In lo.ListColumns
        If Not col.DataBodyRange Is Nothing Then
            If InStr(1, col.Name, "Rate", vbTextCompare) > 0 Or InStr(1, col.Name, "Share", vbTextCompare) > 0 Then col.DataBodyRange.NumberFormat = "0.0%"
        End If
    Next col
End Sub

Public Sub CreateMirrorPivots()
    Dim wb As Workbook
    On Error GoTo Failed
    Set wb = ThisWorkbook
    If Not IsMirror(wb) Then Err.Raise vbObjectError + 106, , "This macro is only for the supplied mirrored workbook."
    ' Pivots retain separate grains: selection share uses DIFlag; upgrade share uses sum of counts.
    MakeSelectionPivot wb, "Community Pivot", "PTCommunity", Array("Region", "Community", "Brand", "Type", "OptionDescription")
    MakeSelectionPivot wb, "Region Pivot", "PTRegion", Array("Region", "Brand", "Type", "OptionDescription")
    MakeSelectionPivot wb, "Company Pivot", "PTCompany", Array("Brand", "Type", "OptionDescription")
    MakeUpgradePivot wb, "Community Upgrade Pivot", "PTCommUpgrade", "Community Upgrades", "LiveCommunityUpgrades", Array("Region", "Community", "Brand", "Type")
    MakeUpgradePivot wb, "Region Upgrades Pivot", "PTRegionUpgrade", "Region Upgrades Summary", "LiveRegionUpgrades", Array("Region", "Brand", "Type")
    MakeUpgradePivot wb, "Company Upgrades Pivot", "PTCompanyUpgrade", "Overall Upgrades", "LiveOverallUpgrades", Array("Brand", "Type")
    MsgBox "Six live PivotTables created.", vbInformation
    Exit Sub
Failed:
    MsgBox "Pivot setup stopped: " & Err.Description & ". Report queries are not deleted.", vbExclamation
End Sub

Private Function NewPivot(ByVal wb As Workbook, ByVal outputSheet As String, ByVal ptName As String, ByVal sourceSheet As String, ByVal tableName As String, ByVal rows As Variant) As PivotTable
    Dim ws As Worksheet, src As ListObject, cache As PivotCache, pt As PivotTable, n As Long, p As Long
    Set ws = wb.Worksheets(outputSheet)
    Set src = wb.Worksheets(sourceSheet).ListObjects(tableName)
    For n = ws.PivotTables.Count To 1 Step -1
        ws.PivotTables(n).TableRange2.Clear
    Next n
    If ws.UsedRange.Rows.Count >= 5 Then ws.Range(ws.Cells(5, 1), ws.Cells(ws.UsedRange.Row + ws.UsedRange.Rows.Count - 1, ws.UsedRange.Column + ws.UsedRange.Columns.Count - 1)).ClearContents
    Set cache = wb.PivotCaches.Create(SourceType:=xlDatabase, SourceData:=src.Name)
    Set pt = cache.CreatePivotTable(TableDestination:=ws.Range("A5"), TableName:=ptName)
    pt.ManualUpdate = True
    For p = LBound(rows) To UBound(rows)
        With pt.PivotFields(CStr(rows(p)))
            .Orientation = xlRowField
            .Position = p + 1
        End With
    Next p
    pt.RowAxisLayout xlTabularRow
    Set NewPivot = pt
End Function

Private Sub MakeSelectionPivot(ByVal wb As Workbook, ByVal outputSheet As String, ByVal ptName As String, ByVal rows As Variant)
    Dim pt As PivotTable, f As PivotField
    Set pt = NewPivot(wb, outputSheet, ptName, "MainData", "LiveMainData", rows)
    pt.AddDataField pt.PivotFields("DIFlag"), "Selections", xlSum
    Set f = pt.AddDataField(pt.PivotFields("DIFlag"), "% of parent selections", xlSum)
    f.Calculation = xlPercentOfParentRow
    f.NumberFormat = "0.0%"
    pt.ManualUpdate = False
End Sub

Private Sub MakeUpgradePivot(ByVal wb As Workbook, ByVal outputSheet As String, ByVal ptName As String, ByVal sourceSheet As String, ByVal tableName As String, ByVal rows As Variant)
    Dim pt As PivotTable, f As PivotField
    Set pt = NewPivot(wb, outputSheet, ptName, sourceSheet, tableName, rows)
    pt.AddDataField pt.PivotFields("EligibleLots"), "Eligible lots", xlSum
    pt.AddDataField pt.PivotFields("UpgradeLots"), "Upgrade lots", xlSum
    pt.CalculatedFields.Add Name:="WeightedRate", Formula:="=UpgradeLots/EligibleLots"
    Set f = pt.AddDataField(pt.PivotFields("WeightedRate"), "Weighted upgrade rate", xlSum)
    f.NumberFormat = "0.0%"
    pt.ManualUpdate = False
End Sub

Public Sub RefreshTakeRateReport()
    Dim wb As Workbook, ws As Worksheet, lo As ListObject, pt As PivotTable
    On Error GoTo Failed
    Set wb = ThisWorkbook
    If Not IsMirror(wb) Then Err.Raise vbObjectError + 107, , "This macro is only for the supplied mirrored workbook."
    ' Synchronous query refresh before pivot refresh.
    For Each ws In wb.Worksheets
        For Each lo In ws.ListObjects
            If Left$(lo.Name, 4) = "Live" Then lo.QueryTable.Refresh BackgroundQuery:=False
        Next lo
    Next ws
    Application.CalculateUntilAsyncQueriesDone
    For Each ws In wb.Worksheets
        For Each pt In ws.PivotTables
            pt.RefreshTable
        Next pt
    Next ws
    Application.Calculate
    MsgBox "Refresh finished. Review the report totals.", vbInformation
    Exit Sub
Failed:
    MsgBox "Refresh stopped: " & Err.Description, vbExclamation
End Sub

Private Function ResolveFolder(ByVal wb As Workbook) As String
    Dim folder As String
    folder = wb.Path & Application.PathSeparator
    If InStr(1, folder, "://", vbTextCompare) = 0 Then
        If Len(Dir(folder & "query_manifest.txt")) > 0 Then
            ResolveFolder = folder
            Exit Function
        End If
    End If
    With Application.FileDialog(msoFileDialogFolderPicker)
        .Title = "Select the extracted Take Rate Mirror folder containing query_manifest.txt"
        .AllowMultiSelect = False
        If .Show = -1 Then ResolveFolder = .SelectedItems(1) & Application.PathSeparator
    End With
End Function

Private Function ReadText(ByVal path As String) As String
    Dim f As Integer
    f = FreeFile
    Open path For Input As #f
    ReadText = Input$(LOF(f), f)
    Close #f
End Function

Private Function IsMirror(ByVal wb As Workbook) As Boolean
    Dim lo As ListObject
    On Error Resume Next
    Set lo = wb.Worksheets("Sales Source").ListObjects("SalesSource")
    IsMirror = Not lo Is Nothing
    On Error GoTo 0
End Function
