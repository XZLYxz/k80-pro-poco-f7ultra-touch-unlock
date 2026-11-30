.text
.global _start
_start:
 ldr x0,[sp]
 cmp x0,#2
 b.ne fail
 ldr x0,[sp,#16]
 ldrb w21,[x0]
 cmp w21,#103
 b.eq valid
 cmp w21,#48
 b.eq valid
 cmp w21,#49
 b.ne fail
valid:
 sub sp,sp,#8192
 mov x0,#-100
 adr x1,path
 mov x2,#2
 mov x3,#0
 mov x8,#56
 svc #0
 tbnz x0,#63,fail
 mov x19,x0
 mov w1,#0x5403
 mov x2,#0
 mov x8,#29
 svc #0
 tbnz x0,#63,fail
 mov x0,sp
 mov x1,#129
zero:
 str xzr,[x0],#8
 subs x1,x1,#1
 b.ne zero
 cmp w21,#103
 b.ne set
 mov w0,#5
 strb w0,[sp,#1]
 b call
set:
 sub w0,w21,#48
 str w0,[sp,#8]
call:
 mov w0,#10
 strb w0,[sp,#1]
 mov w0,#1
 strh w0,[sp,#4]
 mov w0,#1116
 strh w0,[sp,#2]
 mov x0,x19
 mov w1,#0x5400
 movk w1,#0xc408,lsl #16
 mov x2,sp
 mov x8,#29
 svc #0
 tbnz x0,#63,fail
 cmp w21,#103
 b.ne success
 ldr w0,[sp,#8]
 cmp w0,#1
 b.hi fail
 add w0,w0,#48
 strb w0,[sp,#8]
 mov x0,#1
 add x1,sp,#8
 mov x2,#1
 mov x8,#64
 svc #0
success:
 mov x0,#0
 b done
fail:
 mov x0,#1
done:
 mov x8,#93
 svc #0
path: .asciz "/dev/xiaomi-touch"
