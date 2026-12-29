"""Compile the changed retry branches against minimal stand-ins, without network or session data."""
from pathlib import Path
import subprocess,tempfile
root = Path(__file__).resolve().parents[2]
src=(root/'codex-rs/core/src/compact_remote_v2_attempt.rs').read_text()
def section(a,b):
    return src[src.index(a):src.index(b,src.index(a))]
test = r'''
use std::sync::Arc;
#[derive(Clone,Debug,PartialEq)]
enum ResponseItem { Reasoning {id: Option<String>,content:Option<String>,encrypted_content:Option<String>}, Message, CompactionTrigger{} }
#[derive(Clone)]
struct Prompt {input:Vec<ResponseItem>}
struct Status(u16);
impl Status {fn as_u16(&self)->u16 {self.0}}
struct Response { status:Status,body:String }
impl Response { fn extract_error_message(&self)->Option<String>{None} }
enum CodexErrorDetails {UnexpectedStatus(Response), Other}
impl CodexErrorDetails {fn details(&self)->&Self{self}}
struct Client(usize);
impl Client { fn discard_websocket_continuation(&mut self,_:&str){self.0+=1;} }
enum CompactionRequestTransport {Foreground(Client,()), Background}
fn simulate(status:u16, encrypted:bool, text:bool, background:bool, success:bool)->usize {
    let mut transport=if background {CompactionRequestTransport::Background} else {CompactionRequestTransport::Foreground(Client(0),())};
    let original=vec![ResponseItem::Message,ResponseItem::Reasoning{id:Some("rs_test".into()),content:text.then(String::new),encrypted_content:encrypted.then(String::new)},ResponseItem::Message];
    let mut prompt=Arc::new(Prompt{input:original.clone()});
    let mut calls=0;
''' + section('let mut missing_id:', 'let RemoteCompactionV2Output') + '''
    loop {
        calls+=1;
        assert!(calls<=2);
        assert_eq!(prompt.input,original);
''' + section('Arc::make_mut(&mut prompt)\n            .input\n            .push','let trace_prompt') + '''
        if calls==1 {assert_eq!(&wire_prompt.input[..3],original.as_slice());}
        else {
            assert_eq!(wire_prompt.input,vec![ResponseItem::Message,ResponseItem::Message,ResponseItem::CompactionTrigger{}]);
            if success {break;}
        }
        let error=CodexErrorDetails::UnexpectedStatus(Response{status:Status(status),body:"Item with id 'rs_test' not found. Items are not persisted when `store` is set to false.".into()});
''' + section('drop(wire_prompt);','if budget_audio && crate::compact_audio::combined_limit') + '''
        break;
    }
    if matches!(prompt.input.last(), Some(ResponseItem::CompactionTrigger{})) {Arc::make_mut(&mut prompt).input.pop();}
    assert_eq!(prompt.input,original);
    if let CompactionRequestTransport::Foreground(client,_) = transport {assert_eq!(client.0,calls-1);}
    calls
}
#[test]fn retry_and_preserve_history(){for background in [true,false] {for success in [true,false] {assert_eq!(simulate(404,false,false,background,success),2);}}}
#[test]fn no_retry_for_payload_or_other_status(){for (status,enc,text) in [(404,true,false),(404,false,true),(500,false,false)]{assert_eq!(simulate(status,enc,text,false,false),1);}}
''' + src[src.index('fn summary_only_id'):]
with tempfile.TemporaryDirectory() as d:
    f=Path(d)/'check.rs'
    f.write_text(test)
    subprocess.run(['rustc','--edition=2024','-Adead_code','--test',str(f),'-o',str(f.with_suffix(''))],check=True)
    subprocess.run([str(f.with_suffix(''))],check=True)
