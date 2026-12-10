/PROG PICK_PART
/ATTR
COMMENT = "Synthetic pick routine";
DEFAULT_GROUP = 1,*,*,*,*;
/MN
   1:  ! Offline analysis fixture ;
   2:  R[20]=0 ;
   3:  J PR[1] 60% CNT50 ;
   4:  L PR[2] 400mm/sec FINE Offset,PR[10] ;
   5:  DO[30]=ON ;
   6:  WAIT DI[31]=ON ;
   7:  R[20]=1 ;
   8:  L PR[1] 500mm/sec CNT25 ;
/POS
/END
