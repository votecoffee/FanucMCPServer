"""Conditions read values; an assignment writes only its destination occurrence."""
from fanuc_workbench.services.xref import build_xref, register_usage


def test_conditions_assignments_and_repeated_registers(tmp_path):
    (tmp_path / 'MAIN.LS').write_text(
        '/PROG MAIN\n/MN\n'
        '1: WAIT DI[12]=ON ;\n'
        '2: IF R[1]=10,JMP LBL[10] ;\n'
        '3: R[1]=R[1]+R[2] ;\n'
        '4: IF DI[3]=ON,DO[4]=ON ;\n'
        '5: SELECT R[4]=1,JMP LBL[10] ;\n'
        '6: DO[5]=DI[6] ;\n/POS\n/END\n', encoding='utf-8')
    references = build_xref(tmp_path)
    assert [(r.token, r.access) for r in references] == [
        ('DI[12]', 'Read'), ('R[1]', 'Read'),
        ('R[1]', 'Write'), ('R[1]', 'Read'), ('R[2]', 'Read'),
        ('DI[3]', 'Read'), ('DO[4]', 'Write'), ('R[4]', 'Read'),
        ('DO[5]', 'Write'), ('DI[6]', 'Read'),
    ]
    assert register_usage(tmp_path)['R[1]'] == {'Read': 2, 'Write': 1, 'Use': 0}
