/PROG PLACE_PART
/ATTR
COMMENT = "Synthetic place routine";
DEFAULT_GROUP = 1,*,*,*,*;
/MN
   1:  ! Offline analysis fixture ;
   2:  J PR[3] 35% CNT20 ;
   3:  L PR[4] 200mm/sec FINE ;
   4:  DO[30]=OFF ;
   5:  WAIT DI[32]=ON ;
   6:  L PR[3] 400mm/sec CNT20 ;
/POS
/END
