"""Checked numeric values for the probe's fixed, explicitly adopted code scope.

Clause/value/source verification belongs in the NAS maintainer record, not in
candidate packets. No normative prose is copied here.
"""
from bisect import bisect_left
import math

# GB 50009-2012, Table 8.2.1, terrain B (only required height interval).
WIND_HEIGHT_B = ((5.,1.),(10.,1.),(15.,1.13),(20.,1.23),(30.,1.39),(40.,1.52),(50.,1.62))
WALL_SHAPE = 1.3       # Table 8.3.1, item 34: independent solid wall.
OFFICE_Q = 2.          # Table 5.1.1, item 1(1), no optional reduction.
PSI_Q = .7
PSI_W = .6            # 8.1.4.
GAMMA_G = (1.,1.3)    # GB 55001-2021, 3.1.13, adopted boundary values.
GAMMA_Q = 1.5

# Printed values, in thousandths. Recomputing and rounding D.0.5 differs at
# some entries (for example a, lambda/epsilon=100); the printed table governs.
PHI_A = tuple(int(x)/1000 for x in '''
1000 1000 1000 1000 999 999 998 998 997 996
995 994 993 992 991 989 988 986 985 983
981 979 977 976 974 972 970 968 966 964
963 961 959 957 954 952 950 948 946 944
941 939 937 934 932 929 927 924 921 918
916 913 910 907 903 900 897 893 890 886
883 879 875 871 867 862 858 854 849 844
839 834 829 824 818 813 807 801 795 789
783 776 770 763 756 749 742 735 728 721
713 706 698 691 683 676 668 660 653 645
637 630 622 614 607 599 592 584 577 569
562 555 548 541 534 527 520 513 507 500
494 487 481 475 469 463 457 451 445 439
434 428 423 417 412 407 402 397 392 387
382 378 373 368 364 360 355 351 347 343
339 335 331 327 323 319 316 312 308 305
302 298 295 292 288 285 282 279 276 273
270 267 264 261 259 256 253 250 248 245
243 240 238 235 233 231 228 226 224 222
219 217 215 213 211 209 207 205 203 201
199 197 196 194 192 190 188 187 185 183
182 180 178 177 175 174 172 171 169 168
166 165 163 162 161 159 158 157 155 154
153 151 150 149 148 147 145 144 143 142
141 140 139 137 136 135 134 133 132 131
'''.split())
PHI_B = tuple(int(x)/1000 for x in '''
1000 1000 1000 999 999 998 997 996 995 994
992 991 989 987 985 983 981 978 976 973
970 967 963 960 957 953 950 946 943 939
936 932 929 925 921 918 914 910 906 903
899 895 891 886 882 878 874 870 865 861
856 852 847 842 837 833 828 823 818 812
807 802 796 791 785 780 774 768 762 757
751 745 738 732 726 720 713 707 701 694
687 681 674 668 661 654 648 641 634 628
621 614 607 601 594 587 581 574 568 561
555 548 542 535 529 523 517 511 504 498
492 487 481 475 469 464 458 453 447 442
436 431 426 421 416 411 406 401 396 392
387 383 378 374 369 365 361 357 352 348
344 340 337 333 329 325 322 318 314 311
308 304 301 297 294 291 288 285 282 279
276 273 270 267 264 262 259 256 253 251
248 246 243 241 238 236 234 231 229 227
225 222 220 218 216 214 212 210 208 206
204 202 200 198 196 195 193 191 189 188
186 184 183 181 179 178 176 175 173 172
170 169 167 166 164 163 162 160 159 158
156 155 154 152 151 150 149 147 146 145
144 143 142 141 139 138 137 136 135 134
133 132 131 130 129 128 127 126 125 124
123
'''.split())
PHI_C = tuple(int(x)/1000 for x in '''
1000 1000 1000 999 999 998 997 996 995 993
992 990 988 986 983 981 978 976 973 970
966 959 953 947 940 934 928 921 915 909
902 896 890 883 877 871 865 858 852 845
839 833 826 820 813 807 800 794 787 781
774 768 761 755 748 742 735 728 722 715
709 702 695 689 682 675 669 662 656 649
642 636 629 623 616 610 603 597 591 584
578 572 565 559 553 547 541 535 529 523
517 511 505 499 494 488 483 477 471 467
462 458 453 449 445 440 436 432 427 423
419 415 411 407 402 398 394 390 386 383
379 375 371 367 363 360 356 352 349 345
342 338 335 332 328 325 322 318 315 312
309 306 303 300 297 294 291 288 285 282
279 277 274 271 269 266 263 261 258 256
253 251 248 246 244 241 239 237 235 232
230 228 226 224 222 220 218 216 214 212
210 208 206 204 203 201 199 197 195 194
192 190 189 187 185 184 182 181 179 178
176 175 173 172 170 169 167 166 165 163
162 161 159 158 157 155 154 153 152 151
149 148 147 146 145 144 142 141 140 139
138 137 136 135 134 133 132 131 130 129
128 127 126 125 124 123 123 122 121 120
119
'''.split())


def mu_z(height):
    """The question adopts linear interpolation in the printed height table."""
    if not 0 <= height <= WIND_HEIGHT_B[-1][0]:
        raise ValueError('Height outside verified table interval')
    if height <= 10:
        return 1.
    j=bisect_left([z for z,_ in WIND_HEIGHT_B],height)
    a,b=WIND_HEIGHT_B[j-1:j+1]
    return a[1]+(b[1]-a[1])*(height-a[0])/(b[0]-a[0])


def combinations():
    """All extreme vertices for D/Q/W, including absent favorable Q/W.

    The naming rule is public, but factors are not issued in A/M. Permanent
    load is one action; Q is one fully correlated office action, without area
    or story reduction. Wind has both signs. Safety grade II, 50-year life.
    """
    rows=[]
    variable=[('Q0',1.5,0.),('Qp',1.5,1.5*PSI_W),('Qm',1.5,-1.5*PSI_W),
              ('Wp',1.5*PSI_Q,1.5),('Wm',1.5*PSI_Q,-1.5),
              ('W0p',0.,1.5),('W0m',0.,-1.5)]
    for i,g in enumerate(GAMMA_G):
        for name,q,w in variable:
            rows.append(dict(id=f'U{i}-{name}',factors=dict(D=g,Q=q,W=w),limitState='ULS'))
    service=[('Q0',1.,0.),('Qp',1.,PSI_W),('Qm',1.,-PSI_W),
             ('Wp',PSI_Q,1.),('Wm',PSI_Q,-1.),('W0p',0.,1.),('W0m',0.,-1.)]
    for name,q,w in service:
        rows.append(dict(id='S-'+name,factors=dict(D=1.,Q=q,W=w),limitState='SLS'))
    return rows


def phi_table_value(slenderness, curve):
    """GB 50017-2017 Tables D.0.1/D.0.2/D.0.3: integer upper-neighbor lookup.

    The question adopts rounding reduced slenderness upward to an integer.
    Only actually transcribed table entries are accepted.
    """
    if curve not in ('a','b','c') or not math.isfinite(slenderness) or slenderness<0:
        raise ValueError('Verified a/b/c reduced slenderness required')
    lam=math.ceil(slenderness-1e-12)
    table={'a':PHI_A,'b':PHI_B,'c':PHI_C}[curve]
    if lam>=len(table):
        raise ValueError('Reduced slenderness exceeds verified lookup range')
    return table[lam]
