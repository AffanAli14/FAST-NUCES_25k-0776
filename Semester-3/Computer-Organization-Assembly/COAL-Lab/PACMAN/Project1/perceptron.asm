TITLE PacAI32 - Advanced Arcade Pac-Man (PacAI32-v3-fixed.asm)
; =========================================================================
; Course: COAL (EE-2003 / EL-2003) | Architecture: x86 32-bit (MASM)
;
; Design note (the main structural fix):
;   grid[] now holds ONLY the map: EMPTY / FOOD / WALL.
;   The player and the ghosts live in their own coordinate variables and are
;   overlaid by DrawGrid. This removes the old bug where moving a ghost
;   "restored" eaten food from gridTemplate and broke the dot counter.
; =========================================================================

INCLUDE Irvine32.inc

black       = 0
red         = 4
green       = 2
yellow      = 6
cyan        = 3
gray        = 8
lightGray   = 7
lightGreen  = 10
lightCyan   = 11

GRID_ROWS        = 12
GRID_COLS        = 20
TOTAL_NODES      = GRID_ROWS * GRID_COLS
DETECTION_RADIUS = 7
START_LIVES      = 3

CELL_EMPTY  = 0    ; ' '
CELL_FOOD   = 1    ; '.'
CELL_WALL   = 2    ; '#'
CELL_PLAYER = 3    ; '@'  (draw-time only)
CELL_GHOST1 = 4    ; 'G'  (draw-time only)
CELL_GHOST2 = 5    ; 'B'  (draw-time only)
INF_VAL     = 9999

E = CELL_EMPTY
F = CELL_FOOD
W = CELL_WALL

.data
    ; 12x20 map. Spawn cells (0,0) (10,1) (10,18) are plain empty cells.
    gridTemplate BYTE E,F,F,F,W,F,F,F,F,F,F,F,F,F,F,W,F,F,F,F   ; Row 0
                 BYTE F,W,W,F,W,F,W,W,W,W,W,W,W,W,F,W,F,W,W,F   ; Row 1
                 BYTE F,F,W,F,F,F,W,F,F,F,F,F,F,W,F,F,F,W,F,F   ; Row 2
                 BYTE F,F,W,W,W,F,W,F,W,W,W,W,F,W,F,W,W,W,F,F   ; Row 3
                 BYTE F,F,F,F,W,F,F,F,W,F,F,W,F,F,F,W,F,F,F,F   ; Row 4
                 BYTE W,W,W,F,W,W,W,F,W,F,F,W,F,W,W,W,F,W,W,W   ; Row 5
                 BYTE F,F,F,F,F,F,W,F,F,F,F,F,F,W,F,F,F,F,F,F   ; Row 6
                 BYTE F,W,W,W,W,F,W,W,W,F,F,W,W,W,F,W,W,W,W,F   ; Row 7
                 BYTE F,F,F,F,W,F,F,F,F,F,F,F,F,F,F,W,F,F,F,F   ; Row 8
                 BYTE F,W,W,F,W,F,W,W,W,W,W,W,W,W,F,W,F,W,W,F   ; Row 9
                 BYTE F,E,F,F,F,F,F,F,F,W,W,F,F,F,F,F,F,F,E,F   ; Row 10
                 BYTE F,F,F,F,F,F,F,F,F,F,F,F,F,F,F,F,F,F,F,F   ; Row 11

    grid      BYTE TOTAL_NODES DUP(0)
    lives     DWORD START_LIVES
    score     DWORD 0
    foodCount DWORD 0

    playerRow DWORD 0
    playerCol DWORD 0
    ghost1Row DWORD 10
    ghost1Col DWORD 18
    ghost2Row DWORD 10
    ghost2Col DWORD 1

    startRow    DWORD ?
    startCol    DWORD ?
    targetRow   DWORD ?
    targetCol   DWORD ?
    targetNode  DWORD ?
    currNode    DWORD ?
    currRow     DWORD ?
    currCol     DWORD ?
    neighborIdx DWORD ?
    drawRow     DWORD ?
    drawCol     DWORD ?

    g1Active  DWORD 0
    g2Active  DWORD 0

    gScore    DWORD TOTAL_NODES DUP(INF_VAL)
    fScore    DWORD TOTAL_NODES DUP(INF_VAL)
    openSet   BYTE  TOTAL_NODES DUP(0)
    closedSet BYTE  TOTAL_NODES DUP(0)
    parent    DWORD TOTAL_NODES DUP(-1)

    dirRow SDWORD -1, 1, 0, 0
    dirCol SDWORD  0, 0, -1, 1

    cellChars  BYTE ' ', '.', '#', '@', 'G', 'B'
    cellColors BYTE gray, yellow, lightGray, green, red, cyan

    strTitle  BYTE "=== PacAI32: Real Pac-Man (Dual AI Chasers & Proximity Aggro) ===", 0
    strLegend BYTE "Controls: [WASD] Move  [Q] Quit | [@] Player  [G] Red AI  [B] Cyan AI", 0
    strLives  BYTE "Lives: ", 0
    strScore  BYTE "   Score: ", 0
    strFood   BYTE "   Dots Left: ", 0
    strG1Stat BYTE "   [Red AI: ", 0
    strG2Stat BYTE "] [Cyan AI: ", 0
    strClose  BYTE "]      ", 0              ; trailing spaces erase leftovers
    strIdle   BYTE "IDLE", 0
    strChase  BYTE "CHASING!", 0

    strHit    BYTE "CAUGHT BY GHOST! Life Lost! Respawning...", 0
    strBlank  BYTE 50 DUP(' '), 0
    strWin    BYTE "VICTORY! You collected all food dots and beat the AI!", 0
    strLose   BYTE "GAME OVER! You ran out of lives!", 0
    strQuit   BYTE "Game quit by player.", 0
    strFinal  BYTE "Final Score: ", 0
    strPrompt BYTE "Press any key to exit PacAI32...", 0

.code
main PROC
    call Clrscr

    ; Load map and count dots
    mov ecx, 0
    mov foodCount, 0
InitLoop:
    mov al, gridTemplate[ecx]
    mov grid[ecx], al
    cmp al, CELL_FOOD
    jne SkipFood
    inc foodCount
SkipFood:
    inc ecx
    cmp ecx, TOTAL_NODES
    jl InitLoop

    mov lives, START_LIVES
    mov score, 0
    call ResetPositions

GameLoop:
    call DrawHeader
    call DrawGrid

    call CheckCollisions
    cmp eax, 1
    je LifeLostHandler

    ; Read key (turn based: the world advances when the player acts)
    call ReadChar
    or al, 20h
    cmp al, 'q'
    je GameOverQuit

    call ProcessInput           ; EAX = 1 if the player actually moved
    cmp eax, 0
    je GameLoop                 ; wall bump / wrong key: nobody moves

    call CheckCollisions
    cmp eax, 1
    je LifeLostHandler

    cmp foodCount, 0
    je GameOverWin

    ; --- Ghost 1 (Red) ---
    mov esi, OFFSET ghost1Row
    mov edi, OFFSET ghost1Col
    mov ebx, OFFSET g1Active
    call GhostTurn

    ; --- Ghost 2 (Cyan) ---
    mov esi, OFFSET ghost2Row
    mov edi, OFFSET ghost2Col
    mov ebx, OFFSET g2Active
    call GhostTurn

    call CheckCollisions
    cmp eax, 1
    je LifeLostHandler
    jmp GameLoop

LifeLostHandler:
    dec lives
    cmp lives, 0
    je GameOverLose

    call DrawGrid               ; show the moment of capture
    mov dh, GRID_ROWS + 5
    mov dl, 0
    call Gotoxy
    mov eax, yellow + (black * 16)
    call SetTextColor
    mov edx, OFFSET strHit
    call WriteString
    mov eax, 1200
    call Delay

    mov dh, GRID_ROWS + 5       ; erase the banner
    mov dl, 0
    call Gotoxy
    mov edx, OFFSET strBlank
    call WriteString

    call ResetPositions
    jmp GameLoop

GameOverLose:
    mov edx, OFFSET strLose
    mov eax, red + (black * 16)
    jmp ShowBanner

GameOverWin:
    mov edx, OFFSET strWin
    mov eax, green + (black * 16)
    jmp ShowBanner

GameOverQuit:
    mov edx, OFFSET strQuit
    mov eax, yellow + (black * 16)

ShowBanner:
    push eax
    push edx
    call DrawHeader
    call DrawGrid
    mov dh, GRID_ROWS + 5
    mov dl, 0
    call Gotoxy
    pop edx
    pop eax
    call SetTextColor
    call WriteString
    call Crlf
    mov edx, OFFSET strFinal
    call WriteString
    mov eax, score
    call WriteDec
    call Crlf
    mov eax, lightGray + (black * 16)
    call SetTextColor
    call Crlf
    mov edx, OFFSET strPrompt
    call WriteString
    call ReadChar
    exit
main ENDP

; =========================================================================
; ResetPositions: put player and ghosts on their spawn cells.
; (Map and food are untouched.)
; =========================================================================
ResetPositions PROC
    mov playerRow, 0
    mov playerCol, 0
    mov ghost1Row, 10
    mov ghost1Col, 18
    mov ghost2Row, 10
    mov ghost2Col, 1
    mov g1Active, 0
    mov g2Active, 0
    ret
ResetPositions ENDP

; =========================================================================
; CheckCollisions: EAX = 1 if player shares a cell with either ghost
; =========================================================================
CheckCollisions PROC
    mov eax, playerRow
    cmp eax, ghost1Row
    jne CheckG2
    mov eax, playerCol
    cmp eax, ghost1Col
    je Collided
CheckG2:
    mov eax, playerRow
    cmp eax, ghost2Row
    jne NoCollision
    mov eax, playerCol
    cmp eax, ghost2Col
    je Collided
NoCollision:
    mov eax, 0
    ret
Collided:
    mov eax, 1
    ret
CheckCollisions ENDP

; =========================================================================
; ProcessInput: AL = key. Returns EAX = 1 if the player moved, else 0
; =========================================================================
ProcessInput PROC
    push ebx
    push ecx
    mov ecx, playerRow
    mov ebx, playerCol

    cmp al, 'w'
    je MoveUp
    cmp al, 's'
    je MoveDown
    cmp al, 'a'
    je MoveLeft
    cmp al, 'd'
    je MoveRight
    jmp NoMove

MoveUp:
    cmp ecx, 0
    jle NoMove
    dec ecx
    jmp TryMove
MoveDown:
    cmp ecx, GRID_ROWS - 1
    jge NoMove
    inc ecx
    jmp TryMove
MoveLeft:
    cmp ebx, 0
    jle NoMove
    dec ebx
    jmp TryMove
MoveRight:
    cmp ebx, GRID_COLS - 1
    jge NoMove
    inc ebx

TryMove:
    mov eax, ecx
    imul eax, GRID_COLS
    add eax, ebx
    cmp grid[eax], CELL_WALL
    je NoMove

    cmp grid[eax], CELL_FOOD
    jne DoMove
    add score, 10
    dec foodCount
    mov grid[eax], CELL_EMPTY       ; the dot is eaten for good

DoMove:
    mov playerRow, ecx
    mov playerCol, ebx
    mov eax, 1
    jmp DoneInput

NoMove:
    mov eax, 0
DoneInput:
    pop ecx
    pop ebx
    ret
ProcessInput ENDP

; =========================================================================
; GhostTurn: ESI = &ghostRow, EDI = &ghostCol, EBX = &activeFlag
; Wakes the ghost if the player is within DETECTION_RADIUS, runs A* and
; moves it one step. Preserves all registers it is given.
; =========================================================================
GhostTurn PROC
    push playerCol              ; c2
    push playerRow              ; r2
    push DWORD PTR [edi]        ; c1
    push DWORD PTR [esi]        ; r1
    call CalcDist               ; EAX = Manhattan distance
    cmp eax, DETECTION_RADIUS
    jg GhostIdle

    mov DWORD PTR [ebx], 1
    mov eax, [esi]
    mov startRow, eax
    mov eax, [edi]
    mov startCol, eax
    mov eax, playerRow
    mov targetRow, eax
    mov eax, playerCol
    mov targetCol, eax
    call RunAStarSearch         ; pushad/popad inside
    call MoveSingleGhost
    ret

GhostIdle:
    mov DWORD PTR [ebx], 0
    ret
GhostTurn ENDP

; =========================================================================
; MoveSingleGhost: moves the ghost at ([esi],[edi]) one step along the
; A* parent chain toward the player.
; =========================================================================
MoveSingleGhost PROC
    push eax
    push ebx
    push ecx
    push edx

    mov eax, playerRow
    imul eax, GRID_COLS
    add eax, playerCol              ; EAX = target index

    mov ebx, [esi]
    imul ebx, GRID_COLS
    add ebx, [edi]                  ; EBX = ghost index

    cmp eax, ebx
    je DoneGhostStep
    cmp parent[eax * 4], -1
    je DoneGhostStep                ; no path found

    mov ecx, eax
TracePath:
    mov edx, ecx                    ; EDX = node we came from
    mov ecx, parent[ecx * 4]
    cmp ecx, -1
    je DoneGhostStep                ; broken chain (safety)
    cmp ecx, ebx
    jne TracePath

    ; EDX is now the first node after the ghost on the path
    mov eax, edx
    mov edx, 0
    mov ecx, GRID_COLS
    div ecx                         ; EAX = row, EDX = col
    mov [esi], eax
    mov [edi], edx

DoneGhostStep:
    pop edx
    pop ecx
    pop ebx
    pop eax
    ret
MoveSingleGhost ENDP

; =========================================================================
; RunAStarSearch: A* from (startRow,startCol) to (targetRow,targetCol)
; =========================================================================
RunAStarSearch PROC
    pushad

    mov ecx, 0
ResetData:
    mov openSet[ecx], 0
    mov closedSet[ecx], 0
    mov gScore[ecx * 4], INF_VAL
    mov fScore[ecx * 4], INF_VAL
    mov parent[ecx * 4], -1
    inc ecx
    cmp ecx, TOTAL_NODES
    jl ResetData

    mov eax, targetRow
    imul eax, GRID_COLS
    add eax, targetCol
    mov targetNode, eax

    mov ebx, startRow
    imul ebx, GRID_COLS
    add ebx, startCol               ; EBX = start index
    mov gScore[ebx * 4], 0
    mov openSet[ebx], 1

    push startCol
    push startRow
    push targetCol
    push targetRow
    call CalcDist                   ; EAX = h(start); EBX preserved
    mov fScore[ebx * 4], eax

SearchLoop:
    call GetLowestFNode
    cmp eax, -1
    je EndAStar

    mov currNode, eax
    mov openSet[eax], 0
    mov closedSet[eax], 1

    cmp eax, targetNode
    je EndAStar

    mov edx, 0
    mov ecx, GRID_COLS
    div ecx
    mov currRow, eax
    mov currCol, edx
    mov edi, 0

NeighborLoop:
    mov ecx, currRow
    add ecx, dirRow[edi * 4]
    mov esi, currCol
    add esi, dirCol[edi * 4]

    cmp ecx, 0
    jl NextNeighbor
    cmp ecx, GRID_ROWS
    jge NextNeighbor
    cmp esi, 0
    jl NextNeighbor
    cmp esi, GRID_COLS
    jge NextNeighbor

    mov eax, ecx
    imul eax, GRID_COLS
    add eax, esi
    mov neighborIdx, eax

    cmp grid[eax], CELL_WALL
    je NextNeighbor
    cmp closedSet[eax], 1
    je NextNeighbor

    mov ebx, currNode
    mov edx, gScore[ebx * 4]
    inc edx
    cmp edx, gScore[eax * 4]
    jge NextNeighbor

    mov parent[eax * 4], ebx
    mov gScore[eax * 4], edx

    push esi                        ; c2 = neighbor col
    push ecx                        ; r2 = neighbor row
    push targetCol                  ; c1
    push targetRow                  ; r1
    call CalcDist                   ; EAX = h(neighbor)
    mov ebx, neighborIdx
    add eax, gScore[ebx * 4]        ; f = g + h
    mov fScore[ebx * 4], eax
    mov openSet[ebx], 1

NextNeighbor:
    inc edi
    cmp edi, 4
    jl NeighborLoop
    jmp SearchLoop

EndAStar:
    popad
    ret
RunAStarSearch ENDP

; =========================================================================
; CalcDist: Manhattan distance |r1-r2| + |c1-c2|
; Push order: c2, r2, c1, r1  (so r1 is on top). Result in EAX.
; Preserves every other register. Callee cleans the 4 parameters.
; =========================================================================
CalcDist PROC
    push ecx
    mov eax, [esp + 8]              ; r1
    sub eax, [esp + 16]             ; - r2
    jge AbsR
    neg eax
AbsR:
    mov ecx, [esp + 12]             ; c1
    sub ecx, [esp + 20]             ; - c2
    jge AbsC
    neg ecx
AbsC:
    add eax, ecx
    pop ecx
    ret 16
CalcDist ENDP

; =========================================================================
; GetLowestFNode: EAX = open node with the lowest fScore, or -1
; =========================================================================
GetLowestFNode PROC
    push ebx
    push ecx
    mov eax, -1
    mov ebx, INF_VAL
    mov ecx, 0
ScanLoop:
    cmp openSet[ecx], 1
    jne SkipNode
    cmp fScore[ecx * 4], ebx
    jge SkipNode
    mov ebx, fScore[ecx * 4]
    mov eax, ecx
SkipNode:
    inc ecx
    cmp ecx, TOTAL_NODES
    jl ScanLoop
    pop ecx
    pop ebx
    ret
GetLowestFNode ENDP

; =========================================================================
; DrawHeader
; =========================================================================
DrawHeader PROC
    mov dh, 0
    mov dl, 0
    call Gotoxy
    mov eax, yellow + (black * 16)
    call SetTextColor
    mov edx, OFFSET strTitle
    call WriteString
    call Crlf
    mov eax, lightCyan + (black * 16)
    call SetTextColor
    mov edx, OFFSET strLegend
    call WriteString
    call Crlf
    mov edx, OFFSET strLives
    call WriteString
    mov eax, lives
    call WriteDec
    mov edx, OFFSET strScore
    call WriteString
    mov eax, score
    call WriteDec
    mov edx, OFFSET strFood
    call WriteString
    mov eax, foodCount
    call WriteDec

    mov edx, OFFSET strG1Stat
    call WriteString
    cmp g1Active, 1
    je RedChase
    mov edx, OFFSET strIdle
    call WriteString
    jmp CheckCyan
RedChase:
    mov edx, OFFSET strChase
    call WriteString
CheckCyan:
    mov edx, OFFSET strG2Stat
    call WriteString
    cmp g2Active, 1
    je CyanChase
    mov edx, OFFSET strIdle
    call WriteString
    jmp HeaderDone
CyanChase:
    mov edx, OFFSET strChase
    call WriteString
HeaderDone:
    mov edx, OFFSET strClose
    call WriteString
    call Crlf
    call Crlf
    ret
DrawHeader ENDP

; =========================================================================
; DrawGrid: draws the map, then overlays player and ghosts
; =========================================================================
DrawGrid PROC
    pushad
    mov drawRow, 0
RowLoop:
    mov drawCol, 0
ColLoop:
    mov eax, drawRow
    add eax, 4
    mov dh, al
    mov eax, drawCol
    shl eax, 1
    mov dl, al
    call Gotoxy

    ; base cell from the map
    mov eax, drawRow
    imul eax, GRID_COLS
    add eax, drawCol
    movzx ebx, grid[eax]

    ; overlay player
    mov eax, drawRow
    cmp eax, playerRow
    jne NotPlayer
    mov eax, drawCol
    cmp eax, playerCol
    jne NotPlayer
    mov ebx, CELL_PLAYER
NotPlayer:
    ; overlay ghost 1
    mov eax, drawRow
    cmp eax, ghost1Row
    jne NotGhost1
    mov eax, drawCol
    cmp eax, ghost1Col
    jne NotGhost1
    mov ebx, CELL_GHOST1
NotGhost1:
    ; overlay ghost 2
    mov eax, drawRow
    cmp eax, ghost2Row
    jne NotGhost2
    mov eax, drawCol
    cmp eax, ghost2Col
    jne NotGhost2
    mov ebx, CELL_GHOST2
NotGhost2:
    movzx eax, cellColors[ebx]
    call SetTextColor
    mov al, cellChars[ebx]
    call WriteChar
    mov al, ' '
    call WriteChar

    inc drawCol
    cmp drawCol, GRID_COLS
    jl ColLoop
    inc drawRow
    cmp drawRow, GRID_ROWS
    jl RowLoop
    popad
    ret
DrawGrid ENDP

END main