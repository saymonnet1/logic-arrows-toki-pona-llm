.set_terminal_w 120
.set_terminal_h 8
; prompt engine
; Вход: A=база активаций + 0x10 (0xD0=x, 0xE0=h), C=адрес возврата,
; D=scratch-банк (2). Банк возврата — переменная ret_bank.
; Результат после возврата: B=acc_lo, C=acc_hi (signed 16 bit).
jmp main

enter_dot:
  st d, 0x3F
  st a, abase_s
  st c, retaddr_s
  jmp dot

dot:
  clr a
  st a, acc_lo_s
  st a, acc_hi_s
  ldi d, 0xF0
dot_loop:
  ldi c, 0xF0
  add c, d
  ld a, c
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a
  st b, sgn_s
  st c, wmag_s

  ld a, abase_s
  add a, d
  mov b, a
  ld a, b
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a

  ld a, sgn_s
  xor b, a
  neg b
  sar b
  sar b
  sar b
  st b, sgn_s
  ld b, wmag_s
  mov a, c
  shl a
  shl a

  jmp dot_after_ports
port_pad db 0,0,0,0,0,0
dot_after_ports:
  shl a
  or a, b

  ldi b, 0x80
  add b, a
  ld a, b

  ld b, sgn_s
  test a
  jnz dot_nz
  clr b
dot_nz:
  xor a, b
  sub a, b
  ld c, acc_lo_s
  add c, a
  st c, acc_lo_s
  ld c, acc_hi_s
  adc c, b
  st c, acc_hi_s

  inc d
  jnz dot_loop

  ld a, ret_bank
  ld d, retaddr_s
  ld b, acc_lo_s
  ld c, acc_hi_s
  st a, 0x3F
  jmp d

; Копировать один байт: A=банк-источник, B=адрес источника,
; C=адрес в scratch-банке, D=адрес возврата. Банк возврата — ret_bank.
copy_byte:
  st a, 0x3F
  ld a, b
  ldi b, 2
  st b, 0x3F
  st a, c
  ld a, ret_bank
  st a, 0x3F
  jmp d

; Прочитать байт: A=банк, B=адрес, C=банк возврата, D=адрес возврата.
; Результат в A. C должен содержать банк возврата (обычно 1).
read_byte_bank:
  st a, 0x3F
  ld a, b
  st c, 0x3F
  jmp d

; Вызвать код в другом банке: A=банк, B=адрес; C,D остаются аргументами.
; Вызываемая процедура должна сама вернуться через read_byte_bank/return.
call_bank:
  st a, 0x3F
  jmp b

; Возврат в банк: A=банк, D=адрес; B/C сохраняются.
return_bank:
  st a, 0x3F
  jmp d

ret_bank db 1
.bank 1
main:
  ldi a, 8
  ldi b, bank8_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
.bank 3
load_x3:
  mov a, c
  ldi b, 116
  add a, b
  st a, emb3
  clr a
  st a, idx3
  ldi a, 3
  st a, ret_bank
copy3:
  ld a, idx3
  ldi b, 0xE0
  add b, a
  ldi c, 0xC0
  add c, a
  ld a, emb3
  ldi d, copy_ret3
  jmp copy_byte
copy_ret3:
  ld a, idx3
  inc a
  st a, idx3
  ldi b, 16
  cmp a, b
  jnz copy3
  ldi a, 8
  ldi d, xload_ret8
  jmp return_bank
emb3 db 0
idx3 db 0
.bank 8
bank8_main:
tok_loop8:
  ld c, token8
  ldi d, 0
  ldi a, 3
  ldi b, load_x3
  jmp call_bank
xload_ret8:
  ldi a, 7
  ldi b, bank7_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
step8_ret:
  ld a, feed8
  test a
  jz gen_head8
feed_read8:
  ldi b, 0x3E
  ld a, b
  test a
  jz feed_read8
  ldi b, 0xFF
  cmp a, b
  jz feed_done8
  st a, token8
  jmp tok_loop8
feed_done8:
  ldi a, 5
  st a, 0x3E
  clr a
  st a, feed8
gen_head8:
  ldi a, 10
  ldi b, output_head
  ldi c, 0
  ldi d, 0
  jmp call_bank
out8_ret:
  st b, tok8
  ld a, tok8
  ldi b, 2
  cmp a, b
  jz done8
  ld c, tok8
  ld d, first8
  ldi a, 11
  ldi b, print_word
  jmp call_bank
print_ret8:
  clr a
  st a, first8
  ld a, tok8
  st a, token8
  ld a, rem8
  dec a
  st a, rem8
  jnz tok_loop8
  jmp done8
done8:
  ldi a, 0xAA
  st a, 0x3A
  ldi a, 0x55
  st a, 0x3B
spin8:
  jmp spin8

token8 db 1
feed8 db 1
rem8 db 24
first8 db 1
tok8 db 0
.bank 11
print_word:
  st c, token11
  st d, first11

  mov a, c
  shr a
  shr a
  shr a
  shr a
  ldi b, 244
  add a, b
  st a, wbank11

  ld a, token11
  ldi b, 0x0F
  and a, b
  shl a
  shl a
  shl a
  ldi b, 0x80
  add a, b
  st a, waddr11

  ld a, wbank11
  ld b, waddr11
  ldi c, 11
  ldi d, first_ret11
  jmp read_byte_bank
first_ret11:
  test a
  jz done11
  js punct11

  ld b, first11
  test b
  jnz nospace11
  ldi b, 0x20
  st b, 0x3C
nospace11:
  st a, 0x3C
  jmp rest11

punct11:
  ldi b, 0x7F
  and a, b
  st a, 0x3C
  jmp rest11

rest11:
  ld a, waddr11
  inc a
  st a, waddr11
rest_loop11:
  ld a, wbank11
  ld b, waddr11
  ldi c, 11
  ldi d, rest_ret11
  jmp read_byte_bank
rest_ret11:
  test a
  jz done11
  st a, 0x3C
  jmp rest11

done11:
  ldi a, 8
  ldi d, print_ret8
  jmp return_bank

token11 db 0
first11 db 0
wbank11 db 0
waddr11 db 0
.bank 7
bank7_main:
  clr a
  st a, elem7
elem_loop7:
  ld a, elem7
  mov c, a
  ldi a, 9
  ldi b, full_elem
  jmp call_bank
full7_ret:
  ld a, elem7
  ldi c, hbuf7
  add a, c
  st b, a

  ld a, elem7
  inc a
  st a, elem7
  ldi b, 16
  cmp a, b
  jnz elem_loop7

  ldi a, 7
  st a, ret_bank
  clr a
  st a, idx7
copy_loop7:
  ld a, idx7
  ldi b, hbuf7
  add b, a
  ldi c, 0xD0
  add c, a
  ldi a, 7
  ldi d, copyh7_ret
  jmp copy_byte
copyh7_ret:
  ld a, idx7
  inc a
  st a, idx7
  ldi b, 16
  cmp a, b
  jnz copy_loop7
  ldi a, 8
  ldi d, step8_ret
  jmp return_bank

elem7 db 0
idx7 db 0
hbuf7 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 9
full_elem:
  st c, elem9
  clr a
  st a, step9

  ld a, elem9
  ldi b, 20
  add a, b
  mov c, a
  ld a, elem9
  ldi d, 68
  add a, d
  mov d, a
  ldi a, 12
  ldi b, gate_sig
  jmp call_bank
gate9_ret:
  ld a, step9
  test a
  jnz zret9
  st b, rval9
  ldi a, 1
  st a, step9

  ld a, elem9
  ldi b, 36
  add a, b
  mov c, a
  ld a, elem9
  ldi d, 84
  add a, d
  mov d, a
  ldi a, 12
  ldi b, gate_sig
  jmp call_bank
zret9:
  st b, zval9

  ld a, elem9
  mov c, a
  ld d, rval9
  ldi a, 16
  ldi b, gate_n
  jmp call_bank
n9_ret:
  st b, nval9

  ld a, nval9
  ldi b, 4
  add a, b
  shl a
  shl a
  shl a
  ld b, zval9
  or a, b
  mov c, a
  ld d, elem9
  ldi a, 19
  ldi b, h_update_elem
  jmp call_bank
hupd9_ret:
  ldi a, 7
  ldi d, full7_ret
  jmp return_bank

elem9 db 0
step9 db 0
rval9 db 0
zval9 db 0
nval9 db 0
.bank 12
gate_sig:
  st c, rowx12
  st d, rowh12
  clr a
  st a, step12

  ldi a, 14
  ldi b, dot_row
  ld c, rowx12
  ldi d, 0xD0
  jmp call_bank
dot12_ret:
  ld a, step12
  test a
  jnz second12
  st b, xlo12
  st c, xhi12
  ldi a, 1
  st a, step12

  ldi a, 14
  ldi b, dot_row
  ld c, rowh12
  ldi d, 0xE0
  jmp call_bank
second12:
  ld a, xlo12
  add b, a
  ld a, xhi12
  adc c, a
  mov d, c
  mov c, b

  ldi a, 13
  ldi b, lookup_sig
  jmp call_bank
lut12_ret:
  ldi a, 9
  ldi d, gate9_ret
  jmp return_bank

rowx12 db 0
rowh12 db 0
step12 db 0
xlo12 db 0
xhi12 db 0
.bank 14
dot_row:
  st c, src14
  st d, abase14
  ldi a, 14
  st a, ret_bank
  clr a
  st a, idx14
copy14:
  ld a, idx14
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, src14
  ldi d, copy_ret14
  jmp copy_byte
copy_ret14:
  ld a, idx14
  inc a
  st a, idx14
  ldi b, 16
  cmp a, b
  jnz copy14

  ld a, abase14
  ldi c, after_dot14
  ldi d, 2
  jmp enter_dot
after_dot14:
  ldi a, 1
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b
  ldi a, 12
  ldi d, dot12_ret
  jmp return_bank

src14 db 0
abase14 db 0
idx14 db 0
.bank 13
lookup_sig:
  ldi a, 1
  st a, sigflag
  ldi a, 4
  st a, lutbank
  jmp lookup_common
  nop
  nop
  nop
  nop
  nop
  nop
lookup_tanh:
  clr a
  st a, sigflag
  ldi a, 5
  st a, lutbank
  jmp lookup_common
lookup_common:
  st d, pre_high_s
  test d
  js nh_neg
  test d
  jnz nh_pos_clamp
  ldi a, 65
  cmp c, a
  jc nh_lookup
nh_pos_clamp:
  ldi c, 64
  jmp nh_lookup
nh_neg:
  ldi a, 0xFF
  cmp d, a
  jnz nh_neg_clamp
  ldi a, 0xC0
  cmp c, a
  jc nh_neg_clamp
  neg c
  jmp nh_lookup
nh_neg_clamp:
  ldi c, 64
nh_lookup:
  mov b, c
  ldi a, 0x80
  add b, a
  ld a, lutbank
  ldi c, 13
  ldi d, nh_read_ret
  jmp read_byte_bank
nh_read_ret:
  ld b, pre_high_s
  test b
  jns nh_pos_result
  ld b, sigflag
  test b
  jz nh_tanh
  ldi b, 4
  sub b, a
  jmp nh_final
nh_tanh:
  neg a
  mov b, a
  jmp nh_final
nh_pos_result:
  mov b, a
nh_final:
  ldi a, 12
  ldi d, lut12_ret
  jmp return_bank

pre_high_s db 0
lutbank db 0
sigflag db 0
.bank 16
gate_n:
  st c, elem16
  st d, r16

  mov a, c
  ldi b, 52
  add a, b
  st a, ih16
  mov a, c
  ldi b, 100
  add a, b
  st a, hh16

  clr a
  st a, step16

  ldi a, 17
  ldi b, dot_row2
  ld c, ih16
  ldi d, 0xD0
  jmp call_bank
dot16_ret:
  ld a, step16
  test a
  jnz second16
  st b, anlo16
  st c, anhi16
  ldi a, 1
  st a, step16

  ldi a, 17
  ldi b, dot_row2
  ld c, hh16
  ldi d, 0xE0
  jmp call_bank
second16:
  st b, bnlo16
  st c, bnhi16

  clr b
  clr c
  ld d, r16
  test d
  jz mul_done16
mul_loop16:
  ld a, bnlo16
  add b, a
  ld a, bnhi16
  adc c, a
  dec d
  jnz mul_loop16
mul_done16:
  ldi a, 2
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b
  sar c
  rcr b

  ld a, anlo16
  add b, a
  ld a, anhi16
  adc c, a

  mov d, c
  mov c, b
  ldi a, 18
  ldi b, h18_lookup_tanh
  jmp call_bank
lut16_ret:
  ldi a, 9
  ldi d, n9_ret
  jmp return_bank

elem16 db 0
r16 db 0
ih16 db 0
hh16 db 0
step16 db 0
anlo16 db 0
anhi16 db 0
bnlo16 db 0
bnhi16 db 0
.bank 17
dot_row2:
  st c, src17
  st d, abase17
  ldi a, 17
  st a, ret_bank
  clr a
  st a, idx17
copy17:
  ld a, idx17
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, src17
  ldi d, copy_ret17
  jmp copy_byte
copy_ret17:
  ld a, idx17
  inc a
  st a, idx17
  ldi b, 16
  cmp a, b
  jnz copy17

  ld a, abase17
  ldi c, after_dot17
  ldi d, 2
  jmp enter_dot
after_dot17:
  ldi a, 1
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b
  ldi a, 16
  ldi d, dot16_ret
  jmp return_bank

src17 db 0
abase17 db 0
idx17 db 0
.bank 18
h18_lookup_sig:
  ldi a, 1
  st a, h18_sigflag
  ldi a, 4
  st a, h18_lutbank
  jmp h18_lookup_common
  nop
  nop
  nop
  nop
  nop
  nop
h18_lookup_tanh:
  clr a
  st a, h18_sigflag
  ldi a, 5
  st a, h18_lutbank
  jmp h18_lookup_common
h18_lookup_common:
  st d, h18_pre_high_s
  test d
  js h18_nh_neg
  test d
  jnz h18_nh_pos_clamp
  ldi a, 65
  cmp c, a
  jc h18_nh_lookup
h18_nh_pos_clamp:
  ldi c, 64
  jmp h18_nh_lookup
h18_nh_neg:
  ldi a, 0xFF
  cmp d, a
  jnz h18_nh_neg_clamp
  ldi a, 0xC0
  cmp c, a
  jc h18_nh_neg_clamp
  neg c
  jmp h18_nh_lookup
h18_nh_neg_clamp:
  ldi c, 64
h18_nh_lookup:
  mov b, c
  ldi a, 0x80
  add b, a
  ld a, h18_lutbank
  ldi c, 18
  ldi d, h18_nh_read_ret
  jmp read_byte_bank
h18_nh_read_ret:
  ld b, h18_pre_high_s
  test b
  jns h18_nh_pos_result
  ld b, h18_sigflag
  test b
  jz h18_nh_tanh
  ldi b, 4
  sub b, a
  jmp h18_nh_final
h18_nh_tanh:
  neg a
  mov b, a
  jmp h18_nh_final
h18_nh_pos_result:
  mov b, a
h18_nh_final:
  ldi a, 16
  ldi d, lut16_ret
  jmp return_bank

h18_pre_high_s db 0
h18_lutbank db 0
h18_sigflag db 0
.bank 19
h_update_elem:
  st c, zn19
  mov b, d
  ldi a, 0xD0
  add b, a
  ldi a, 2
  ldi c, 19
  ldi d, hread19
  jmp read_byte_bank
hread19:
  st a, hsm19

  ld a, zn19
  ldi b, 0x07
  and a, b
  st a, z19

  ld a, zn19
  shr a
  shr a
  shr a
  ldi b, 4
  sub a, b
  st a, n19

  ld b, hsm19
  ldi a, h_table
  add b, a
  ld a, b
  st a, h19

  ld a, z19
  ldi b, 4
  sub b, a
  ld a, n19
  clr c
  test b
  jz done1
loop1:
  add c, a
  dec b
  jnz loop1
done1:
  st c, p19

  ld b, z19
  ld a, h19
  clr c
  test b
  jz done2
loop2:
  add c, a
  dec b
  jnz loop2
done2:
  ld a, p19
  add c, a
  ldi a, 2
  add c, a
  sar c
  sar c
  mov b, c
  test b
  jns pos19
  neg b
  ldi a, 8
  add b, a
pos19:
  ldi a, 9
  ldi d, hupd9_ret
  jmp return_bank

zn19 db 0
hsm19 db 0
z19 db 0
n19 db 0
h19 db 0
p19 db 0
h_table db 0,1,2,3,4,5,6,7,0,255,254,253,252,251,250,249
.bank 10
output_head:
  ldi a, 10
  st a, ret_bank
  clr a
  st a, vidx10
  ldi a, 0x3F
  st a, bestlo10
  ldi a, 0xFE
  st a, besthi10
  clr a
  st a, besttok10

vloop10:
  ld a, vidx10
  ldi b, 116
  add a, b
  st a, embbank10
  clr a
  st a, idx10
copy10:
  ld a, idx10
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, embbank10
  ldi d, copy_ret10
  jmp copy_byte
copy_ret10:
  ld a, idx10
  inc a
  st a, idx10
  ldi b, 16
  cmp a, b
  jnz copy10

  ldi a, 0xE0
  ldi c, after_dot10
  ldi d, 2
  jmp enter_dot
after_dot10:
  ld a, vidx10
  test a
  jz notbest10
  ldi d, 1
  cmp a, d
  jz notbest10

  ld a, besthi10
  cmp c, a
  jz lowcmp10
  js notbest10
  jmp newbest10
lowcmp10:
  ld a, bestlo10
  cmp b, a
  jc notbest10
  jz notbest10
newbest10:
  st b, bestlo10
  st c, besthi10
  ld a, vidx10
  st a, besttok10
notbest10:
  ld a, vidx10
  inc a
  st a, vidx10
  ldi b, 128
  cmp a, b
  jnz vloop10

  ld b, besttok10
  ldi a, 8
  ldi d, out8_ret
  jmp return_bank

vidx10 db 0
embbank10 db 0
idx10 db 0
bestlo10 db 0
besthi10 db 0
besttok10 db 0
.bank 2
  prompt_engine_bank2_0 db 0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,0,2,4,6,8,10,12,14,0,3,6,9,12,15,18,21
  prompt_engine_bank2_1 db 0,4,8,12,16,20,24,28,0,5,10,15,20,25,30,35,0,6,12,18,24,30,36,42,0,7,14,21,28,35,42,49
  prompt_engine_bank2_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank2_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  wmag_s db 0
  sgn_s db 0
  acc_lo_s db 0
  acc_hi_s db 0
  abase_s db 0
  retaddr_s db 0
.bank 4
  prompt_engine_bank4_0 db 2,2,2,2,2,3,3,3,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  prompt_engine_bank4_1 db 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  prompt_engine_bank4_2 db 4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank4_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 5
  prompt_engine_bank5_0 db 0,0,1,1,2,2,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  prompt_engine_bank5_1 db 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  prompt_engine_bank5_2 db 4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank5_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 20
  prompt_engine_bank20_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank20_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank20_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank20_3 db 1,0,10,13,11,4,11,9,10,9,3,10,10,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 36
  prompt_engine_bank36_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank36_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank36_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank36_3 db 1,1,0,0,1,10,0,1,1,3,9,1,0,0,9,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 52
  prompt_engine_bank52_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank52_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank52_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank52_3 db 0,4,0,4,1,0,0,3,2,9,0,4,3,9,1,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 68
  prompt_engine_bank68_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank68_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank68_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank68_3 db 9,11,14,10,10,12,0,1,3,0,2,3,4,12,2,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 84
  prompt_engine_bank84_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank84_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank84_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank84_3 db 9,1,0,0,3,0,11,0,9,1,0,1,0,1,9,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 100
  prompt_engine_bank100_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank100_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank100_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank100_3 db 10,3,9,1,10,0,0,1,0,1,9,12,1,0,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 21
  prompt_engine_bank21_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank21_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank21_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank21_3 db 10,9,3,15,1,10,13,0,1,7,7,13,11,5,5,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 37
  prompt_engine_bank37_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank37_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank37_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank37_3 db 7,10,1,4,2,15,10,13,3,15,0,1,3,4,1,7,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 53
  prompt_engine_bank53_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank53_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank53_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank53_3 db 9,9,1,7,10,2,4,10,2,1,10,12,1,11,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 69
  prompt_engine_bank69_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank69_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank69_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank69_3 db 0,3,11,1,1,0,2,0,7,2,9,4,3,0,10,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 85
  prompt_engine_bank85_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank85_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank85_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank85_3 db 2,12,15,2,10,14,4,13,7,10,12,7,15,0,7,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 101
  prompt_engine_bank101_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank101_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank101_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank101_3 db 1,4,9,0,9,0,0,10,1,1,13,9,1,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 22
  prompt_engine_bank22_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank22_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank22_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank22_3 db 1,3,11,9,2,0,2,10,1,2,0,10,2,9,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 38
  prompt_engine_bank38_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank38_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank38_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank38_3 db 11,9,9,2,1,11,0,2,2,1,0,1,3,10,11,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 54
  prompt_engine_bank54_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank54_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank54_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank54_3 db 2,0,0,0,1,0,2,10,9,0,9,1,10,1,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 70
  prompt_engine_bank70_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank70_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank70_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank70_3 db 9,1,1,2,1,10,1,1,10,0,9,2,2,0,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 86
  prompt_engine_bank86_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank86_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank86_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank86_3 db 9,0,0,5,0,9,1,0,0,0,1,0,1,1,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 102
  prompt_engine_bank102_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank102_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank102_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank102_3 db 0,9,3,3,2,0,0,0,10,0,0,0,11,2,1,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 23
  prompt_engine_bank23_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank23_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank23_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank23_3 db 2,4,10,9,1,10,10,7,9,1,2,11,0,9,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 39
  prompt_engine_bank39_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank39_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank39_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank39_3 db 3,0,0,10,2,10,9,0,0,11,0,0,0,0,10,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 55
  prompt_engine_bank55_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank55_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank55_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank55_3 db 0,0,2,2,0,10,9,0,0,9,9,9,2,9,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 71
  prompt_engine_bank71_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank71_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank71_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank71_3 db 2,9,0,2,11,11,9,1,11,11,13,3,1,5,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 87
  prompt_engine_bank87_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank87_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank87_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank87_3 db 1,0,5,0,9,10,0,0,13,0,9,1,0,0,9,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 103
  prompt_engine_bank103_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank103_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank103_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank103_3 db 0,2,3,1,1,0,11,0,9,11,2,9,0,11,9,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 24
  prompt_engine_bank24_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank24_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank24_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank24_3 db 1,0,13,0,1,0,10,11,2,2,10,0,11,2,14,13,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 40
  prompt_engine_bank40_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank40_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank40_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank40_3 db 1,1,0,0,0,9,0,1,2,0,10,9,0,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 56
  prompt_engine_bank56_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank56_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank56_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank56_3 db 9,9,1,1,2,9,1,1,1,11,0,9,1,10,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 72
  prompt_engine_bank72_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank72_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank72_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank72_3 db 10,1,0,1,2,9,4,11,1,0,12,9,5,10,12,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 88
  prompt_engine_bank88_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank88_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank88_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank88_3 db 9,1,9,0,2,10,10,1,1,1,2,10,0,0,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 104
  prompt_engine_bank104_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank104_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank104_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank104_3 db 9,0,3,9,1,0,9,10,2,11,2,0,0,9,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 25
  prompt_engine_bank25_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank25_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank25_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank25_3 db 0,1,9,10,2,2,10,14,0,0,1,3,0,0,9,13,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 41
  prompt_engine_bank41_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank41_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank41_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank41_3 db 3,4,1,0,9,11,0,1,1,9,9,0,2,1,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 57
  prompt_engine_bank57_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank57_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank57_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank57_3 db 0,10,9,0,0,0,9,12,2,2,9,9,10,10,0,13,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 73
  prompt_engine_bank73_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank73_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank73_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank73_3 db 1,3,2,0,2,9,9,11,0,4,10,1,0,9,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 89
  prompt_engine_bank89_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank89_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank89_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank89_3 db 3,0,1,2,2,2,0,1,3,1,10,0,10,1,11,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 105
  prompt_engine_bank105_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank105_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank105_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank105_3 db 1,9,11,11,2,0,10,2,1,2,10,9,1,1,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 26
  prompt_engine_bank26_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank26_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank26_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank26_3 db 1,1,0,3,6,1,1,11,10,12,9,3,3,9,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 42
  prompt_engine_bank42_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank42_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank42_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank42_3 db 3,0,2,5,1,12,2,10,1,2,0,10,2,1,0,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 58
  prompt_engine_bank58_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank58_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank58_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank58_3 db 1,9,2,3,9,0,2,15,0,0,0,0,0,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 74
  prompt_engine_bank74_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank74_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank74_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank74_3 db 0,9,12,0,2,1,12,1,4,9,9,1,1,9,3,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 90
  prompt_engine_bank90_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank90_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank90_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank90_3 db 10,9,0,1,4,12,13,0,1,2,5,2,1,0,13,6,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 106
  prompt_engine_bank106_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank106_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank106_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank106_3 db 10,9,10,0,0,9,4,9,10,13,5,3,1,14,9,5,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 27
  prompt_engine_bank27_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank27_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank27_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank27_3 db 0,14,2,0,2,0,0,4,0,11,9,0,4,11,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 43
  prompt_engine_bank43_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank43_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank43_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank43_3 db 0,0,10,1,0,9,10,4,3,10,11,10,4,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 59
  prompt_engine_bank59_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank59_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank59_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank59_3 db 0,1,0,0,0,0,0,0,9,9,0,0,0,9,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 75
  prompt_engine_bank75_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank75_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank75_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank75_3 db 3,13,0,0,0,0,2,9,0,0,0,0,5,14,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 91
  prompt_engine_bank91_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank91_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank91_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank91_3 db 9,2,14,1,2,1,1,10,1,6,13,9,5,0,12,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 107
  prompt_engine_bank107_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank107_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank107_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank107_3 db 0,3,1,0,1,10,1,7,9,9,1,0,5,9,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 28
  prompt_engine_bank28_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank28_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank28_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank28_3 db 2,9,0,9,11,11,10,11,1,1,12,2,0,1,11,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 44
  prompt_engine_bank44_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank44_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank44_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank44_3 db 3,2,0,0,0,11,2,9,2,9,1,2,2,1,9,5,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 60
  prompt_engine_bank60_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank60_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank60_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank60_3 db 3,9,9,3,3,0,0,0,3,11,9,9,1,1,1,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 76
  prompt_engine_bank76_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank76_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank76_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank76_3 db 1,1,1,0,2,9,0,1,10,9,0,0,11,12,1,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 92
  prompt_engine_bank92_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank92_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank92_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank92_3 db 9,9,3,0,1,0,2,0,10,3,1,9,2,0,9,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 108
  prompt_engine_bank108_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank108_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank108_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank108_3 db 2,0,11,0,2,1,9,0,3,12,4,0,9,0,2,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 29
  prompt_engine_bank29_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank29_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank29_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank29_3 db 15,13,10,3,3,2,4,6,9,15,10,9,10,0,11,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 45
  prompt_engine_bank45_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank45_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank45_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank45_3 db 2,2,6,4,3,10,1,3,2,12,0,0,10,2,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 61
  prompt_engine_bank61_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank61_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank61_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank61_3 db 15,1,9,3,1,9,9,9,10,0,6,9,1,10,1,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 77
  prompt_engine_bank77_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank77_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank77_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank77_3 db 3,9,1,1,1,10,2,1,12,10,2,3,4,0,11,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 93
  prompt_engine_bank93_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank93_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank93_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank93_3 db 1,2,0,1,1,12,4,0,9,4,2,3,1,1,12,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 109
  prompt_engine_bank109_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank109_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank109_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank109_3 db 11,10,4,2,11,9,2,0,11,2,0,12,4,10,2,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 30
  prompt_engine_bank30_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank30_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank30_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank30_3 db 0,12,12,1,2,1,12,1,10,0,1,11,1,9,5,6,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 46
  prompt_engine_bank46_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank46_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank46_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank46_3 db 1,3,0,0,2,11,9,10,2,2,11,9,1,1,9,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 62
  prompt_engine_bank62_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank62_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank62_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank62_3 db 0,2,2,0,10,0,0,9,1,9,9,1,0,1,10,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 78
  prompt_engine_bank78_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank78_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank78_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank78_3 db 3,10,9,1,0,10,1,1,1,1,4,0,0,0,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 94
  prompt_engine_bank94_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank94_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank94_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank94_3 db 3,1,2,3,4,0,0,9,9,9,0,1,1,9,1,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 110
  prompt_engine_bank110_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank110_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank110_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank110_3 db 10,2,10,9,2,0,10,9,3,2,10,10,9,3,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 31
  prompt_engine_bank31_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank31_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank31_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank31_3 db 10,11,12,1,3,7,9,9,0,10,9,4,5,0,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 47
  prompt_engine_bank47_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank47_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank47_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank47_3 db 7,3,9,7,3,15,10,9,2,14,13,1,3,14,1,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 63
  prompt_engine_bank63_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank63_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank63_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank63_3 db 1,1,1,4,9,14,10,1,3,0,1,3,2,2,9,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 79
  prompt_engine_bank79_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank79_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank79_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank79_3 db 10,11,9,1,9,2,0,13,0,0,10,11,9,0,4,13,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 95
  prompt_engine_bank95_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank95_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank95_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank95_3 db 1,9,11,1,2,10,9,3,0,9,0,10,3,11,10,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 111
  prompt_engine_bank111_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank111_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank111_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank111_3 db 0,9,4,1,0,10,9,1,3,1,3,4,4,1,0,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 32
  prompt_engine_bank32_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank32_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank32_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank32_3 db 0,11,9,10,1,2,5,9,11,0,1,0,3,14,0,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 48
  prompt_engine_bank48_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank48_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank48_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank48_3 db 5,13,2,13,14,9,9,10,2,14,10,10,6,13,3,5,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 64
  prompt_engine_bank64_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank64_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank64_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank64_3 db 1,0,0,11,9,0,1,1,0,9,10,1,0,0,10,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 80
  prompt_engine_bank80_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank80_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank80_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank80_3 db 3,0,9,0,0,9,11,10,9,9,0,0,9,11,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 96
  prompt_engine_bank96_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank96_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank96_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank96_3 db 1,9,1,3,2,9,4,3,6,15,6,5,11,9,9,6,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 112
  prompt_engine_bank112_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank112_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank112_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank112_3 db 1,10,9,9,0,1,11,9,11,0,9,0,1,9,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 33
  prompt_engine_bank33_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank33_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank33_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank33_3 db 3,3,2,2,11,10,9,0,10,3,9,9,7,12,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 49
  prompt_engine_bank49_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank49_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank49_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank49_3 db 0,2,1,1,3,13,2,11,9,9,9,2,1,9,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 65
  prompt_engine_bank65_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank65_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank65_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank65_3 db 13,9,0,9,11,0,3,5,1,0,3,0,1,0,2,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 81
  prompt_engine_bank81_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank81_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank81_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank81_3 db 11,9,0,4,3,11,1,1,1,10,5,1,3,9,12,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 97
  prompt_engine_bank97_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank97_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank97_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank97_3 db 12,1,9,1,0,12,2,1,11,10,3,2,10,0,1,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 113
  prompt_engine_bank113_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank113_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank113_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank113_3 db 10,9,2,12,1,9,0,1,10,0,0,14,3,2,9,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 34
  prompt_engine_bank34_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank34_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank34_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank34_3 db 4,9,1,3,0,11,1,10,2,0,11,15,10,0,5,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 50
  prompt_engine_bank50_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank50_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank50_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank50_3 db 7,2,1,9,2,9,9,1,3,0,10,1,9,10,9,7,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 66
  prompt_engine_bank66_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank66_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank66_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank66_3 db 3,2,9,9,3,10,12,0,2,1,9,7,10,6,2,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 82
  prompt_engine_bank82_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank82_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank82_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank82_3 db 11,9,10,2,1,0,1,1,1,1,0,0,3,9,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 98
  prompt_engine_bank98_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank98_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank98_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank98_3 db 10,0,10,0,0,2,10,2,1,10,1,5,1,9,0,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 114
  prompt_engine_bank114_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank114_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank114_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank114_3 db 9,0,1,0,9,9,1,10,1,10,1,3,9,1,3,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 35
  prompt_engine_bank35_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank35_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank35_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank35_3 db 7,1,3,9,5,9,0,10,0,10,10,14,1,10,10,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 51
  prompt_engine_bank51_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank51_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank51_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank51_3 db 7,1,2,9,3,15,9,9,4,12,12,4,1,9,12,7,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 67
  prompt_engine_bank67_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank67_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank67_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank67_3 db 5,3,2,9,0,14,11,1,4,9,10,3,1,1,11,5,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 83
  prompt_engine_bank83_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank83_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank83_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank83_3 db 1,1,2,10,4,1,1,1,3,9,4,10,11,10,1,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 99
  prompt_engine_bank99_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank99_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank99_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank99_3 db 15,9,10,1,13,10,9,2,2,9,4,1,10,9,6,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 115
  prompt_engine_bank115_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank115_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank115_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_bank115_3 db 1,9,10,1,9,10,0,0,0,10,13,3,0,0,2,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 116
  prompt_engine_emb0_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb0_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb0_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb0_3 db 14,11,11,3,2,15,7,11,7,14,9,7,13,11,6,7,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 117
  prompt_engine_emb1_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb1_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb1_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb1_3 db 9,15,15,15,10,0,5,9,11,1,11,7,15,4,7,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 118
  prompt_engine_emb2_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb2_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb2_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb2_3 db 15,1,15,2,9,6,14,4,12,6,7,7,4,6,7,5,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 119
  prompt_engine_emb3_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb3_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb3_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb3_3 db 15,1,12,0,13,1,9,1,11,4,2,13,1,1,1,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 120
  prompt_engine_emb4_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb4_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb4_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb4_3 db 13,4,15,2,11,5,11,0,5,11,1,0,11,0,4,13,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 121
  prompt_engine_emb5_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb5_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb5_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb5_3 db 2,1,10,0,12,3,1,14,11,2,10,9,14,1,14,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 122
  prompt_engine_emb6_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb6_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb6_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb6_3 db 0,2,13,13,1,3,12,1,0,4,13,1,9,2,15,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 123
  prompt_engine_emb7_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb7_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb7_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb7_3 db 0,4,0,0,12,0,12,6,0,2,5,3,12,3,11,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 124
  prompt_engine_emb8_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb8_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb8_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb8_3 db 3,2,3,14,4,11,0,3,12,10,11,0,15,2,12,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 125
  prompt_engine_emb9_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb9_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb9_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb9_3 db 10,11,2,10,11,4,0,0,10,1,2,14,0,11,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 126
  prompt_engine_emb10_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb10_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb10_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb10_3 db 0,9,11,11,12,1,10,2,13,9,6,12,3,0,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 127
  prompt_engine_emb11_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb11_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb11_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb11_3 db 9,4,10,9,7,2,13,12,13,4,6,4,12,2,1,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 128
  prompt_engine_emb12_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb12_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb12_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb12_3 db 15,10,2,1,1,9,11,9,3,3,4,10,2,1,2,14,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 129
  prompt_engine_emb13_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb13_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb13_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb13_3 db 0,4,9,12,10,2,0,4,11,11,2,1,10,0,11,13,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 130
  prompt_engine_emb14_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb14_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb14_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb14_3 db 2,15,10,9,2,6,1,0,0,13,2,13,9,0,1,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 131
  prompt_engine_emb15_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb15_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb15_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb15_3 db 0,4,14,3,9,3,11,1,10,2,11,9,2,15,0,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 132
  prompt_engine_emb16_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb16_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb16_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb16_3 db 1,1,2,9,10,2,9,1,10,7,1,0,14,0,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 133
  prompt_engine_emb17_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb17_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb17_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb17_3 db 9,9,3,2,11,1,11,0,0,4,0,10,1,9,4,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 134
  prompt_engine_emb18_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb18_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb18_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb18_3 db 13,10,1,0,0,2,1,0,14,9,5,13,9,0,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 135
  prompt_engine_emb19_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb19_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb19_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb19_3 db 9,3,1,0,2,4,0,2,14,0,9,1,9,9,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 136
  prompt_engine_emb20_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb20_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb20_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb20_3 db 11,1,3,9,0,1,3,9,3,10,1,9,0,13,11,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 137
  prompt_engine_emb21_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb21_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb21_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb21_3 db 10,13,9,9,1,6,1,1,12,3,3,4,15,6,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 138
  prompt_engine_emb22_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb22_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb22_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb22_3 db 9,0,13,2,3,4,9,0,3,10,9,15,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 139
  prompt_engine_emb23_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb23_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb23_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb23_3 db 0,9,7,2,10,1,0,10,0,3,9,9,10,0,1,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 140
  prompt_engine_emb24_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb24_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb24_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb24_3 db 10,13,0,10,9,1,11,0,10,10,3,0,1,11,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 141
  prompt_engine_emb25_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb25_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb25_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb25_3 db 0,2,10,0,2,12,4,1,0,4,2,13,9,0,0,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 142
  prompt_engine_emb26_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb26_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb26_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb26_3 db 11,15,13,10,13,11,0,0,11,1,9,10,9,10,11,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 143
  prompt_engine_emb27_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb27_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb27_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb27_3 db 1,1,12,7,3,3,12,1,4,9,9,11,10,15,9,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 144
  prompt_engine_emb28_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb28_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb28_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb28_3 db 10,2,12,9,9,2,0,2,1,1,9,13,4,12,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 145
  prompt_engine_emb29_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb29_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb29_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb29_3 db 12,0,4,0,9,1,3,10,11,11,0,1,0,11,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 146
  prompt_engine_emb30_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb30_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb30_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb30_3 db 12,9,14,0,0,4,3,1,12,2,0,1,4,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 147
  prompt_engine_emb31_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb31_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb31_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb31_3 db 10,2,12,1,0,2,1,2,0,3,10,11,3,11,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 148
  prompt_engine_emb32_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb32_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb32_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb32_3 db 11,0,13,0,9,3,0,1,5,3,1,12,9,13,9,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 149
  prompt_engine_emb33_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb33_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb33_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb33_3 db 10,9,0,1,5,4,4,0,14,1,0,10,2,10,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 150
  prompt_engine_emb34_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb34_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb34_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb34_3 db 9,0,14,3,0,4,9,0,4,3,1,13,9,12,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 151
  prompt_engine_emb35_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb35_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb35_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb35_3 db 13,2,9,2,0,9,1,1,12,0,10,10,0,12,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 152
  prompt_engine_emb36_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb36_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb36_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb36_3 db 10,12,0,10,1,2,1,2,10,9,0,11,0,10,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 153
  prompt_engine_emb37_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb37_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb37_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb37_3 db 1,1,2,10,0,3,1,2,12,12,0,0,12,3,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 154
  prompt_engine_emb38_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb38_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb38_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb38_3 db 9,11,9,10,9,2,9,0,11,0,3,9,0,10,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 155
  prompt_engine_emb39_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb39_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb39_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb39_3 db 13,0,12,2,0,1,1,1,10,0,9,9,2,9,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 156
  prompt_engine_emb40_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb40_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb40_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb40_3 db 9,0,9,2,3,4,7,2,11,11,7,1,1,11,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 157
  prompt_engine_emb41_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb41_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb41_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb41_3 db 11,9,4,1,0,1,4,11,13,10,2,2,0,11,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 158
  prompt_engine_emb42_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb42_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb42_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb42_3 db 12,13,0,0,2,3,2,0,12,0,1,9,0,11,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 159
  prompt_engine_emb43_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb43_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb43_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb43_3 db 10,0,12,2,9,1,9,1,3,9,9,10,1,1,9,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 160
  prompt_engine_emb44_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb44_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb44_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb44_3 db 10,12,2,0,0,1,1,1,0,0,1,11,2,11,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 161
  prompt_engine_emb45_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb45_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb45_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb45_3 db 9,3,0,0,0,1,10,9,10,11,0,0,11,3,4,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 162
  prompt_engine_emb46_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb46_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb46_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb46_3 db 14,0,0,0,2,1,3,0,13,0,2,0,1,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 163
  prompt_engine_emb47_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb47_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb47_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb47_3 db 0,10,6,2,10,0,0,10,0,3,9,9,9,1,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 164
  prompt_engine_emb48_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb48_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb48_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb48_3 db 13,9,2,9,1,4,3,0,7,1,2,0,3,10,9,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 165
  prompt_engine_emb49_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb49_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb49_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb49_3 db 12,0,0,9,2,2,2,1,9,2,9,11,1,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 166
  prompt_engine_emb50_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb50_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb50_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb50_3 db 1,10,1,11,2,4,1,1,7,0,10,11,4,11,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 167
  prompt_engine_emb51_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb51_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb51_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb51_3 db 10,12,1,9,0,0,9,0,10,0,1,0,9,11,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 168
  prompt_engine_emb52_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb52_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb52_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb52_3 db 11,12,12,0,0,3,4,0,11,4,0,9,3,0,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 169
  prompt_engine_emb53_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb53_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb53_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb53_3 db 0,9,10,0,3,4,2,1,7,0,0,11,5,1,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 170
  prompt_engine_emb54_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb54_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb54_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb54_3 db 9,3,0,0,3,2,0,1,13,12,1,1,12,9,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 171
  prompt_engine_emb55_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb55_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb55_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb55_3 db 0,0,3,3,12,0,1,14,10,0,0,9,14,0,9,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 172
  prompt_engine_emb56_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb56_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb56_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb56_3 db 14,0,0,2,3,0,4,0,13,10,4,2,9,14,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 173
  prompt_engine_emb57_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb57_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb57_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb57_3 db 1,12,14,9,10,0,0,1,1,9,6,0,4,0,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 174
  prompt_engine_emb58_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb58_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb58_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb58_3 db 10,10,2,1,0,2,5,10,15,1,2,0,1,11,1,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 175
  prompt_engine_emb59_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb59_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb59_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb59_3 db 0,6,12,10,10,1,10,11,11,0,0,2,11,1,0,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 176
  prompt_engine_emb60_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb60_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb60_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb60_3 db 0,12,10,0,11,2,1,1,10,3,0,0,4,11,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 177
  prompt_engine_emb61_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb61_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb61_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb61_3 db 9,1,9,1,0,0,1,1,11,1,9,10,2,12,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 178
  prompt_engine_emb62_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb62_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb62_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb62_3 db 12,2,0,1,9,9,2,1,11,1,11,0,0,12,1,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 179
  prompt_engine_emb63_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb63_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb63_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb63_3 db 0,4,2,3,10,0,1,0,11,1,2,1,11,3,5,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 180
  prompt_engine_emb64_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb64_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb64_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb64_3 db 11,2,0,9,0,1,1,1,10,10,0,1,9,9,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 181
  prompt_engine_emb65_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb65_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb65_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb65_3 db 11,1,9,0,1,2,3,1,2,2,0,9,1,1,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 182
  prompt_engine_emb66_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb66_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb66_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb66_3 db 10,12,1,9,0,1,0,1,9,0,2,9,0,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 183
  prompt_engine_emb67_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb67_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb67_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb67_3 db 10,0,0,2,1,1,5,0,12,1,2,0,0,10,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 184
  prompt_engine_emb68_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb68_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb68_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb68_3 db 12,9,10,0,1,3,3,1,10,1,0,0,2,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 185
  prompt_engine_emb69_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb69_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb69_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb69_3 db 10,0,0,1,1,1,3,1,2,1,5,10,0,10,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 186
  prompt_engine_emb70_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb70_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb70_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb70_3 db 10,12,1,9,2,2,1,0,10,0,0,0,0,12,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 187
  prompt_engine_emb71_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb71_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb71_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb71_3 db 9,4,5,0,13,10,9,3,0,1,6,5,13,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 188
  prompt_engine_emb72_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb72_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb72_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb72_3 db 11,1,2,1,9,0,4,0,0,0,1,0,9,12,0,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 189
  prompt_engine_emb73_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb73_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb73_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb73_3 db 9,9,1,0,11,1,0,1,10,1,1,0,1,10,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 190
  prompt_engine_emb74_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb74_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb74_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb74_3 db 9,10,2,0,9,1,0,1,9,1,0,1,2,10,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 191
  prompt_engine_emb75_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb75_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb75_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb75_3 db 0,0,10,0,10,0,9,1,10,0,1,0,3,11,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 192
  prompt_engine_emb76_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb76_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb76_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb76_3 db 9,2,9,9,11,1,0,0,9,10,1,0,13,3,10,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 193
  prompt_engine_emb77_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb77_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb77_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb77_3 db 9,0,10,3,10,0,0,1,0,10,2,0,11,3,1,12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 194
  prompt_engine_emb78_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb78_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb78_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb78_3 db 10,10,10,0,1,1,1,0,10,2,9,9,2,12,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 195
  prompt_engine_emb79_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb79_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb79_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb79_3 db 12,2,2,0,13,13,10,5,0,10,6,7,13,5,10,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 196
  prompt_engine_emb80_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb80_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb80_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb80_3 db 0,10,0,10,2,3,2,1,6,0,9,11,4,9,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 197
  prompt_engine_emb81_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb81_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb81_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb81_3 db 0,9,9,9,9,1,9,1,9,0,1,0,2,10,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 198
  prompt_engine_emb82_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb82_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb82_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb82_3 db 11,1,9,1,9,1,4,1,9,0,2,0,1,10,1,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 199
  prompt_engine_emb83_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb83_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb83_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb83_3 db 0,10,11,0,0,9,1,2,10,9,3,0,2,1,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 200
  prompt_engine_emb84_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb84_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb84_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb84_3 db 15,10,3,3,11,9,3,1,2,3,7,9,2,3,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 201
  prompt_engine_emb85_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb85_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb85_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb85_3 db 10,1,0,1,0,0,4,1,9,1,2,1,1,10,2,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 202
  prompt_engine_emb86_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb86_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb86_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb86_3 db 9,10,10,2,12,9,9,1,10,0,9,1,1,10,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 203
  prompt_engine_emb87_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb87_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb87_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb87_3 db 12,0,1,2,0,0,3,1,11,2,1,1,1,11,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 204
  prompt_engine_emb88_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb88_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb88_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb88_3 db 11,10,0,0,0,2,2,0,2,10,2,0,0,10,9,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 205
  prompt_engine_emb89_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb89_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb89_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb89_3 db 11,2,9,1,9,0,2,1,9,1,10,1,1,11,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 206
  prompt_engine_emb90_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb90_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb90_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb90_3 db 0,9,9,0,0,1,1,1,10,2,0,1,3,9,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 207
  prompt_engine_emb91_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb91_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb91_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb91_3 db 0,9,10,1,9,0,3,1,9,1,3,1,2,9,0,10,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 208
  prompt_engine_emb92_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb92_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb92_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb92_3 db 12,9,11,9,9,1,2,1,10,0,0,2,1,9,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 209
  prompt_engine_emb93_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb93_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb93_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb93_3 db 10,0,9,1,9,1,1,1,0,1,0,0,2,10,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 210
  prompt_engine_emb94_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb94_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb94_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb94_3 db 15,0,15,3,9,15,1,9,2,2,4,9,11,9,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 211
  prompt_engine_emb95_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb95_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb95_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb95_3 db 10,9,1,0,0,0,1,1,9,0,1,2,1,10,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 212
  prompt_engine_emb96_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb96_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb96_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb96_3 db 10,9,0,1,11,1,1,0,9,2,0,0,0,10,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 213
  prompt_engine_emb97_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb97_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb97_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb97_3 db 9,10,0,0,9,0,1,1,9,0,3,1,2,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 214
  prompt_engine_emb98_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb98_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb98_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb98_3 db 0,10,9,9,10,1,0,1,0,0,1,1,2,10,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 215
  prompt_engine_emb99_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb99_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb99_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb99_3 db 12,9,0,2,0,1,5,9,9,0,1,2,0,11,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 216
  prompt_engine_emb100_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb100_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb100_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb100_3 db 0,0,9,0,12,9,0,2,9,2,0,0,3,10,4,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 217
  prompt_engine_emb101_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb101_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb101_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb101_3 db 10,1,9,1,10,1,1,1,4,2,0,0,2,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 218
  prompt_engine_emb102_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb102_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb102_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb102_3 db 10,9,11,9,10,9,0,1,1,10,1,0,1,10,1,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 219
  prompt_engine_emb103_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb103_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb103_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb103_3 db 9,9,1,0,10,1,1,1,1,1,1,0,1,9,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 220
  prompt_engine_emb104_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb104_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb104_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb104_3 db 11,0,0,3,0,1,4,0,12,1,0,2,0,10,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 221
  prompt_engine_emb105_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb105_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb105_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb105_3 db 0,9,10,0,10,0,1,2,9,0,1,1,2,9,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 222
  prompt_engine_emb106_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb106_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb106_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb106_3 db 9,10,10,0,0,1,1,1,1,0,2,0,2,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 223
  prompt_engine_emb107_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb107_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb107_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb107_3 db 9,9,0,0,9,0,0,1,0,0,0,1,1,10,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 224
  prompt_engine_emb108_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb108_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb108_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb108_3 db 11,10,10,1,0,2,2,1,1,1,2,1,2,9,0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 225
  prompt_engine_emb109_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb109_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb109_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb109_3 db 9,1,10,1,9,1,1,1,0,0,9,9,2,11,3,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 226
  prompt_engine_emb110_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb110_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb110_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb110_3 db 15,10,15,3,10,13,2,1,2,1,1,1,9,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 227
  prompt_engine_emb111_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb111_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb111_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb111_3 db 0,9,11,1,0,0,1,0,10,1,0,1,3,11,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 228
  prompt_engine_emb112_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb112_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb112_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb112_3 db 11,0,1,0,0,1,3,1,1,1,0,1,0,9,2,9,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 229
  prompt_engine_emb113_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb113_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb113_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb113_3 db 0,10,0,0,10,9,1,1,1,0,3,1,2,9,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 230
  prompt_engine_emb114_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb114_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb114_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb114_3 db 12,0,0,2,0,1,4,0,10,0,2,1,0,10,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 231
  prompt_engine_emb115_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb115_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb115_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb115_3 db 11,1,11,1,11,0,2,0,4,2,1,0,2,9,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 232
  prompt_engine_emb116_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb116_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb116_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb116_3 db 10,3,10,2,12,9,0,1,9,1,9,0,1,11,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 233
  prompt_engine_emb117_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb117_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb117_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb117_3 db 11,0,10,0,1,9,1,1,9,1,0,1,1,9,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 234
  prompt_engine_emb118_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb118_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb118_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb118_3 db 10,9,9,1,12,0,2,0,0,2,0,0,0,10,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 235
  prompt_engine_emb119_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb119_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb119_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb119_3 db 12,0,1,1,11,9,3,1,0,2,10,1,9,10,3,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 236
  prompt_engine_emb120_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb120_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb120_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb120_3 db 9,2,12,2,12,0,1,1,1,1,9,0,1,10,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 237
  prompt_engine_emb121_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb121_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb121_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb121_3 db 10,9,9,0,11,0,2,1,1,0,0,0,0,10,4,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 238
  prompt_engine_emb122_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb122_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb122_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb122_3 db 10,0,0,1,9,0,2,1,0,1,0,1,1,10,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 239
  prompt_engine_emb123_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb123_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb123_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb123_3 db 15,10,15,4,11,14,3,0,2,0,1,2,9,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 240
  prompt_engine_emb124_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb124_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb124_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb124_3 db 15,12,15,5,15,12,1,0,4,1,1,2,9,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 241
  prompt_engine_emb125_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb125_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb125_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb125_3 db 15,10,15,3,10,15,2,9,3,1,2,2,10,9,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 242
  prompt_engine_emb126_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb126_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb126_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb126_3 db 9,9,0,1,11,0,1,1,2,0,0,0,0,9,4,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 243
  prompt_engine_emb127_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb127_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb127_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  prompt_engine_emb127_3 db 10,2,11,2,11,1,2,0,1,2,0,1,1,9,2,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 244
  token_engine_words244_0 db 60,112,97,100,62,0,0,0,60,98,111,115,62,0,0,0,60,101,111,115,62,0,0,0,60,117,110,107,62,0,0,0
  token_engine_words244_1 db 60,110,117,109,62,0,0,0,108,105,0,0,0,0,0,0,112,105,0,0,0,0,0,0,174,0,0,0,0,0,0,0
  token_engine_words244_2 db 101,0,0,0,0,0,0,0,106,97,110,0,0,0,0,0,109,97,0,0,0,0,0,0,108,97,0,0,0,0,0,0
  token_engine_words244_3 db 110,105,0,0,0,0,0,0,108,111,110,0,0,0,0,0,116,101,110,112,111,0,0,0,109,117,116,101,0,0,0,0
.bank 245
  token_engine_words245_0 db 172,0,0,0,0,0,0,0,111,110,97,0,0,0,0,0,116,111,107,105,0,0,0,0,116,97,119,97,0,0,0,0
  token_engine_words245_1 db 107,97,109,97,0,0,0,0,186,0,0,0,0,0,0,0,110,97,110,112,97,0,0,0,109,105,0,0,0,0,0,0
  token_engine_words245_2 db 110,97,115,105,110,0,0,0,97,108,97,0,0,0,0,0,116,111,109,111,0,0,0,0,108,117,107,97,0,0,0,0
  token_engine_words245_3 db 115,117,108,105,0,0,0,0,107,101,110,0,0,0,0,0,108,97,119,97,0,0,0,0,108,105,108,105,0,0,0,0
.bank 246
  token_engine_words246_0 db 119,97,110,0,0,0,0,0,115,111,110,97,0,0,0,0,116,117,0,0,0,0,0,0,112,111,110,97,0,0,0,0
  token_engine_words246_1 db 110,105,109,105,0,0,0,0,116,97,110,0,0,0,0,0,107,117,108,117,112,117,0,0,97,110,116,101,0,0,0,0
  token_engine_words246_2 db 106,111,0,0,0,0,0,0,119,105,108,101,0,0,0,0,115,105,116,101,108,101,110,0,97,108,101,0,0,0,0,0
  token_engine_words246_3 db 105,106,111,0,0,0,0,0,116,97,115,111,0,0,0,0,112,97,108,105,0,0,0,0,115,105,110,97,0,0,0,0
.bank 247
  token_engine_words247_0 db 112,105,110,105,0,0,0,0,109,117,115,105,0,0,0,0,115,105,107,101,0,0,0,0,105,108,111,0,0,0,0,0
  token_engine_words247_1 db 115,101,119,105,0,0,0,0,115,117,110,111,0,0,0,0,107,101,112,101,107,101,110,0,111,0,0,0,0,0,0,0
  token_engine_words247_2 db 112,97,110,97,0,0,0,0,112,111,107,97,0,0,0,0,112,105,108,105,110,0,0,0,101,110,0,0,0,0,0,0
  token_engine_words247_3 db 116,101,108,111,0,0,0,0,119,97,119,97,0,0,0,0,105,107,101,0,0,0,0,0,97,0,0,0,0,0,0,0
.bank 248
  token_engine_words248_0 db 115,97,109,97,0,0,0,0,115,105,110,0,0,0,0,0,108,105,112,117,0,0,0,0,108,117,107,105,110,0,0,0
  token_engine_words248_1 db 117,116,97,108,97,0,0,0,119,101,107,97,0,0,0,0,107,97,108,97,109,97,0,0,161,0,0,0,0,0,0,0
  token_engine_words248_2 db 97,119,101,110,0,0,0,0,115,111,119,101,108,105,0,0,107,111,110,0,0,0,0,0,107,105,119,101,110,0,0,0
  token_engine_words248_3 db 97,110,117,0,0,0,0,0,107,105,110,0,0,0,0,0,109,97,110,105,0,0,0,0,191,0,0,0,0,0,0,0
.bank 249
  token_engine_words249_0 db 109,117,110,0,0,0,0,0,108,105,110,106,97,0,0,0,109,111,108,105,0,0,0,0,105,110,115,97,0,0,0,0
  token_engine_words249_1 db 115,101,109,101,0,0,0,0,112,97,107,97,108,97,0,0,107,97,115,105,0,0,0,0,109,111,107,117,0,0,0,0
  token_engine_words249_2 db 111,112,101,110,0,0,0,0,110,97,115,97,0,0,0,0,115,105,106,101,108,111,0,0,97,110,112,97,0,0,0,0
  token_engine_words249_3 db 109,97,109,97,0,0,0,0,115,101,108,105,0,0,0,0,105,110,108,105,0,0,0,0,108,101,110,0,0,0,0,0
.bank 250
  token_engine_words250_0 db 109,101,108,105,0,0,0,0,112,111,107,105,0,0,0,0,110,101,110,97,0,0,0,0,97,108,97,115,97,0,0,0
  token_engine_words250_1 db 107,111,0,0,0,0,0,0,112,105,109,101,106,97,0,0,107,105,112,105,115,105,0,0,119,97,115,111,0,0,0,0
  token_engine_words250_2 db 111,108,105,110,0,0,0,0,115,101,108,111,0,0,0,0,115,105,110,112,105,110,0,0,112,97,108,105,115,97,0,0
  token_engine_words250_3 db 101,115,117,110,0,0,0,0,107,117,108,101,0,0,0,0,115,111,110,107,111,0,0,0,110,111,107,97,0,0,0,0
.bank 251
  token_engine_words251_0 db 108,97,112,101,0,0,0,0,115,117,112,97,0,0,0,0,107,117,116,101,0,0,0,0,108,101,116,101,0,0,0,0
  token_engine_words251_1 db 115,117,119,105,0,0,0,0,117,116,97,0,0,0,0,0,109,105,106,101,0,0,0,0,109,111,110,115,117,116,97,0
  token_engine_words251_2 db 119,97,108,111,0,0,0,0,97,107,101,115,105,0,0,0,106,97,107,105,0,0,0,0,108,111,115,105,0,0,0,0
  token_engine_words251_3 db 109,101,119,105,107,97,0,0,110,105,106,111,110,0,0,0,112,105,112,105,0,0,0,0,108,111,106,101,0,0,0,0
