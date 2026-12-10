/PROG CELL_MAIN
/ATTR
COMMENT = "Offline pipeline example";
DEFAULT_GROUP = 1,*,*,*,*;
/MN
   1:  ! Synthetic saved-backup example ;
   2:  ! Wait for the PLC part-ready handshake ;
   3:  UFRAME_NUM=1 ;
   4:  UTOOL_NUM=1 ;
   5:  R[10]=0 ;
   6:  DO[20]=OFF ;
   7:  LBL[100] ;
   8:  WAIT DI[11]=ON ;
   9:  IF DI[13]=OFF,JMP LBL[900] ;
  10:  DO[20]=ON ;
  11:  CALL PICK_PART ;
  12:  IF R[20]<>1,JMP LBL[900] ;
  13:  CALL PLACE_PART ;
  14:  R[10]=R[10]+1 ;
  15:  DO[21]=ON ;
  16:  WAIT DI[12]=OFF ;
  17:  DO[21]=OFF ;
  18:  DO[20]=OFF ;
  19:  JMP LBL[100] ;
  20:  LBL[900] ;
  21:  DO[22]=ON ;
  22:  WAIT DI[14]=ON ;
  23:  DO[22]=OFF ;
  24:  JMP LBL[100] ;
/POS
/END
