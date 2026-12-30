"""Emit the SageMaker Pipelines definition for one release. Adapted from the workshop repo."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MINIMUMS = json.loads((ROOT / "config/release_criteria.json").read_text())["minimums"]


def parameter_name(metric):
    return "Minimum" + "".join(part.capitalize() for part in metric.split("_"))


(
    bucket, dataset_uri, training_image, serving_image, job_role,
    package_group, version, training_type, evaluation_type, serving_type, training_mode,
) = sys.argv[1:]

if training_mode not in ("processing", "training"):
    raise SystemExit("TRIAGE_TRAINING_MODE must be processing or training")

model_prefix = {
    "Std:Join": {
        "On": "/",
        "Values": [f"s3://{bucket}/training-output", {"Get": "Execution.PipelineExecutionId"}],
    }
}
if training_mode == "processing":
    model_uri = {
        "Std:Join": {"On": "/", "Values": [*model_prefix["Std:Join"]["Values"], "model.tar.gz"]}
    }
else:
    model_uri = {"Get": "Steps.TrainModel.ModelArtifacts.S3ModelArtifacts"}
report_prefix = {
    "Std:Join": {
        "On": "/",
        "Values": [f"s3://{bucket}/evaluation-output", {"Get": "Execution.PipelineExecutionId"}],
    }
}
report_uri = {
    "Std:Join": {
        "On": "/",
        "Values": [*report_prefix["Std:Join"]["Values"], "evaluation.json"],
    }
}

training = {
    "Name": "TrainModel",
    "Type": "Training",
    "Arguments": {
        "RoleArn": job_role,
        "AlgorithmSpecification": {"TrainingImage": training_image, "TrainingInputMode": "File"},
        "InputDataConfig": [{
            "ChannelName": "train",
            "DataSource": {"S3DataSource": {
                "S3DataType": "S3Prefix",
                "S3Uri": dataset_uri,
                "S3DataDistributionType": "FullyReplicated",
            }},
        }],
        "OutputDataConfig": {"S3OutputPath": f"s3://{bucket}/training-output"},
        "ResourceConfig": {"InstanceType": training_type, "InstanceCount": 1, "VolumeSizeInGB": 10},
        "StoppingCondition": {"MaxRuntimeInSeconds": 900},
        "Environment": {
            "TRIAGE_MODEL_VERSION": version,
        },
        "EnableNetworkIsolation": True,
    },
}


def processing_input(name, uri):
    return {
        "InputName": name,
        "S3Input": {
            "S3Uri": uri,
            "LocalPath": f"/opt/ml/processing/{name}",
            "S3DataType": "S3Prefix",
            "S3InputMode": "File",
            "S3DataDistributionType": "FullyReplicated",
        },
    }


if training_mode == "processing":
    # Accounts without a training-instance quota can train the same code in a processing job.
    training = {
        "Name": "TrainModel",
        "Type": "Processing",
        "Arguments": {
            "RoleArn": job_role,
            "AppSpecification": {
                "ImageUri": training_image,
                "ContainerEntrypoint": ["python", "/opt/program/train.py"],
            },
            "Environment": {
                "TRIAGE_DATA_PATH": "/opt/ml/processing/data/messages.csv",
                "TRIAGE_MODEL_DIR": "/tmp/model",
                "TRIAGE_ARCHIVE_PATH": "/opt/ml/processing/model/model.tar.gz",
                "TRIAGE_MODEL_VERSION": version,
            },
            "ProcessingInputs": [processing_input("data", dataset_uri)],
            "ProcessingResources": {
                "ClusterConfig": {"InstanceCount": 1, "InstanceType": training_type, "VolumeSizeInGB": 10}
            },
            "ProcessingOutputConfig": {"Outputs": [{
                "OutputName": "model",
                "S3Output": {
                    "S3Uri": model_prefix,
                    "LocalPath": "/opt/ml/processing/model",
                    "S3UploadMode": "EndOfJob",
                },
            }]},
            "NetworkConfig": {"EnableNetworkIsolation": True},
            "StoppingCondition": {"MaxRuntimeInSeconds": 900},
        },
    }

evaluation = {
    "Name": "EvaluateModel",
    "DependsOn": ["TrainModel"],
    "Type": "Processing",
    "PropertyFiles": [{
        "PropertyFileName": "EvaluationReport",
        "OutputName": "evaluation",
        "FilePath": "evaluation.json",
    }],
    "Arguments": {
        "RoleArn": job_role,
        "AppSpecification": {
            "ImageUri": training_image,
            "ContainerEntrypoint": ["python", "/opt/program/evaluate.py"],
            "ContainerArguments": [
                "--model", "/opt/ml/processing/model/model.tar.gz",
                "--data", "/opt/ml/processing/data/messages.csv",
                "--report", "/opt/ml/processing/evaluation/evaluation.json",
            ],
        },
        "ProcessingInputs": [processing_input("model", model_uri), processing_input("data", dataset_uri)],
        "ProcessingResources": {
            "ClusterConfig": {"InstanceCount": 1, "InstanceType": evaluation_type, "VolumeSizeInGB": 10}
        },
        "ProcessingOutputConfig": {"Outputs": [{
            "OutputName": "evaluation",
            "S3Output": {
                "S3Uri": report_prefix,
                "LocalPath": "/opt/ml/processing/evaluation",
                "S3UploadMode": "EndOfJob",
            },
        }]},
        "NetworkConfig": {"EnableNetworkIsolation": True},
        "StoppingCondition": {"MaxRuntimeInSeconds": 900},
    },
}
register = {
    "Name": "RegisterCandidate",
    "Type": "RegisterModel",
    "Arguments": {
        "ModelPackageGroupName": package_group,
        "ModelPackageDescription": f"Triage pipeline release {version}",
        "ModelApprovalStatus": "PendingManualApproval",
        "SkipModelValidation": "All",
        "CustomerMetadataProperties": {"ReleaseVersion": version},
        "InferenceSpecification": {
            "Containers": [{"Image": serving_image, "ModelDataUrl": model_uri}],
            "SupportedContentTypes": ["application/json"],
            "SupportedResponseMIMETypes": ["application/json"],
            "SupportedRealtimeInferenceInstanceTypes": [serving_type],
        },
        "ModelMetrics": {"ModelQuality": {
            "Statistics": {"ContentType": "application/json", "S3Uri": report_uri},
        }},
    },
}
gate = {
    "Name": "CheckReleaseCriteria",
    "Type": "Condition",
    "Arguments": {
        # Every condition must hold, or the pipeline fails and nothing is registered.
        "Conditions": [
            {
                "Type": "GreaterThanOrEqualTo",
                "LeftValue": {"Std:JsonGet": {
                    "PropertyFile": {"Get": "Steps.EvaluateModel.PropertyFiles.EvaluationReport"},
                    "Path": f"multiclass_classification_metrics.{metric}.value",
                }},
                "RightValue": {"Get": f"Parameters.{parameter_name(metric)}"},
            }
            for metric in MINIMUMS
        ],
        "IfSteps": [register],
        "ElseSteps": [{
            "Name": "RejectCandidate",
            "Type": "Fail",
            "Arguments": {"ErrorMessage": "The candidate does not meet the release criteria."},
        }],
    },
}

print(json.dumps({
    "Version": "2020-12-01",
    "Parameters": [
        {"Name": parameter_name(metric), "Type": "Float", "DefaultValue": minimum}
        for metric, minimum in MINIMUMS.items()
    ],
    "Steps": [training, evaluation, gate],
}, indent=2))
