// Standalone registry test. Link with src/atto_host_console.c only.
#include "atto/abi.h"
#include <assert.h>
atto_value_t atto_nil(void) { return (atto_value_t){.tag=ATTO_NIL}; }
static void receive(void *ctx, uint64_t pid, atto_value_t msg, atto_value_t *out) {
  (void)ctx; (void)msg;
  *out = (atto_value_t){.tag=ATTO_PID, .u.pid=pid};
}
static int fail(void *ctx, uint64_t pid, atto_value_t init) {
  (void)init;
  *(uint64_t*)ctx = pid;
  return 1;
}
int main(void) {
  const atto_host_t *h=atto_console_host();
  uint64_t stale=0;
  atto_actor_ops_t ops={.ctx=&stale,.on_message=receive,.on_spawn=fail};
  assert(atto_actor_spawn(h,&ops,atto_nil())==0 && stale==1);
  ops.on_spawn=NULL;
  uint64_t id=atto_actor_spawn(h,&ops,atto_nil());
  assert(id==2);
  ops.on_message=NULL;
  assert(h->send(h->ctx,id,atto_nil()).u.pid==id);
  assert(h->send(h->ctx,stale,atto_nil()).tag==ATTO_NIL);
  assert(!atto_actor_spawn(h,&ops,atto_nil()));
  ops.on_message=receive;
  for(uint64_t i=3;i<=256;++i) assert(atto_actor_spawn(h,&ops,atto_nil())==i);
  assert(!atto_actor_spawn(h,&ops,atto_nil()));
}
