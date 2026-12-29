#!/usr/bin/env python3
"""Static Android backup policy fixture, not Android build/device proof."""
import copy,json,xml.etree.ElementTree as E
from pathlib import Path
NS="{http://schemas.android.com/apk/res/android}"
DOMAINS={"root","file","database","sharedpref","external","device_root","device_file","device_database","device_sharedpref"}
CLASSES={"model_artifacts","model_catalog","mini_app_payloads","consent_ledger","history","receipt_journal","local_prompt_logs"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def check_rules(node):
    require(len(node)==len(DOMAINS) and all(e.tag=="exclude" and set(e.attrib)=={"domain","path"} and e.get("path")=="." for e in node),"deny all fixture")
    require({e.get("domain") for e in node}==DOMAINS,"missing domain")
def validate(m,l,d,p):
    app=E.fromstring(m).find("application");require(app is not None,"manifest application")
    require(app.get(NS+"allowBackup")=="false" and app.get(NS+"fullBackupContent")=="@xml/local_only_legacy"
            and app.get(NS+"dataExtractionRules")=="@xml/local_only_modern" and app.get(NS+"backupAgent") is None,"backup manifest explicit")
    root=E.fromstring(l);require(root.tag=="full-backup-content","legacy");check_rules(root)
    root=E.fromstring(d);require(root.tag=="data-extraction-rules" and [n.tag for n in root]==["cloud-backup","device-transfer"],"separate cloud and device transfer")
    for node in root:check_rules(node)
    require(p["status"]=="planned" and p["evidence_class"]=="PLANNED_ANDROID_BACKUP_POLICY_FIXTURE_ONLY"
            and p["physical_devices"]==0 and all(p[k] is None for k in ("actual_android_build","actual_backup_restore_artifacts",
            "actual_cross_platform_transfer_test","actual_ios_backup_evidence","local_only_storage_gate")),"no measured evidence")
    require(p["cross_platform_transfer_enrollment"]=="not_enrolled_no_bundle_or_team_identity","cross-platform no enrollment")
    classes=p["sensitive_classes"]
    require(len(classes)==len(CLASSES) and {c["class"] for c in classes}==CLASSES,"sensitive inventory")
    require(all(c["planned_location"]=="getNoBackupFilesDir" and c["credential_encrypted_required"] is True and c["external_export"] is False for c in classes),"private no-backup plan")
def packet(root):
    m=(root/"manifest-fixture.xml").read_text();l=(root/"local_only_legacy.xml").read_text();d=(root/"local_only_modern.xml").read_text();p=json.loads((root/"planned-storage.json").read_text())
    validate(m,l,d,p);neg=[]
    def reject(label,ma=m,le=l,mo=d,pl=p):
        try:validate(ma,le,mo,pl)
        except ValueError:neg.append(label)
        else:raise AssertionError(label)
    reject("allowBackup true",ma=m.replace('allowBackup="false"','allowBackup="true"'))
    reject("custom backup agent",ma=m.replace('<application ','<application android:backupAgent=".Unknown" '))
    reject("legacy missing external",le=l.replace('<exclude domain="external" path="."/>',''))
    reject("modern missing device transfer",mo=d.split("  <device-transfer>")[0]+"</data-extraction-rules>")
    reject("cloud include",mo=d.replace("<exclude","<include",1))
    reject("device root omitted",mo=d.replace('<exclude domain="device_root" path="."/>','',1))
    x=copy.deepcopy(p);x["sensitive_classes"][0]["planned_location"]="getFilesDir";reject("sensitive file backup path",pl=x)
    x=copy.deepcopy(p);x["cross_platform_transfer_enrollment"]="enrolled";reject("unapproved cross-platform enrollment",pl=x)
    x=copy.deepcopy(p);x["local_only_storage_gate"]=True;reject("static policy promoted to proof",pl=x)
    return {"evidence_class":"HOST_ANDROID_BACKUP_POLICY_STATIC_CONTRACT_ONLY","valid_fixture":1,
        "legacy_excluded_domains":len(DOMAINS),"cloud_excluded_domains":len(DOMAINS),"device_transfer_excluded_domains":len(DOMAINS),
        "sensitive_classes":len(CLASSES),"negative_controls":neg,"android_builds":0,"physical_devices":0,
        "actual_backup_restore_runs":0,"actual_cloud_transfer_proof":False,"actual_ios_proof":False}
if __name__=="__main__":print(json.dumps(packet(Path(__file__).resolve().parent),indent=2))
