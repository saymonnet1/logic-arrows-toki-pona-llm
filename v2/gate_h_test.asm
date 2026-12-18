; gate with x and h contributions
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
  ldi a, 4
  st a, 0x3E
  ldi a, 9
  ldi b, bank9_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
.bank 9
bank9_main:
  ldi a, 12
  ldi b, gate_sig
  ldi c, 20
  ldi d, 21
  jmp call_bank
gate9_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt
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
.bank 2
  gate_h_bank2_0 db 0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7,0,2,4,6,8,10,12,14,0,3,6,9,12,15,18,21
  gate_h_bank2_1 db 0,4,8,12,16,20,24,28,0,5,10,15,20,25,30,35,0,6,12,18,24,30,36,42,0,7,14,21,28,35,42,49
  gate_h_bank2_2 db 13,10,1,0,0,2,1,0,14,9,5,13,9,0,0,2,11,2,9,0,2,11,0,0,11,3,12,12,10,3,12,12
  gate_h_bank2_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  wmag_s db 0
  sgn_s db 0
  acc_lo_s db 0
  acc_hi_s db 0
  abase_s db 0
  retaddr_s db 0
.bank 4
  gate_h_bank4_0 db 2,2,2,2,2,3,3,3,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_h_bank4_1 db 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_h_bank4_2 db 4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank4_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 5
  gate_h_bank5_0 db 0,0,1,1,2,2,3,3,3,3,3,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_h_bank5_1 db 4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4
  gate_h_bank5_2 db 4,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank5_3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 20
  gate_h_bank20_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank20_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank20_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank20_3 db 1,0,10,13,11,4,11,9,10,9,3,10,10,0,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.bank 21
  gate_h_bank21_0 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank21_1 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank21_2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  gate_h_bank21_3 db 9,11,14,10,10,12,0,1,3,0,2,3,4,12,2,2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
