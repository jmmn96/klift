# Aurora Serverless v2 (PostgreSQL 16) with a minimum of 0 ACUs: the instance pauses after
# db_auto_pause_seconds with no connections, so you pay for compute only while you use the app.
# The first request after a pause waits up to ~15 s while it resumes (the app retries).
# Newest Aurora PostgreSQL 16.x. Match on the version, not parameter_group_family: AWS returns
# no versions when DescribeDBEngineVersions is filtered by family (checked 20 Dec 2026).
data "aws_rds_engine_version" "pg" {
  engine  = "aurora-postgresql"
  version = "16"
  latest  = true
}

resource "aws_db_subnet_group" "db" {
  name       = local.name
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_rds_cluster" "db" {
  cluster_identifier = local.name
  engine             = "aurora-postgresql"
  engine_mode        = "provisioned"
  engine_version     = data.aws_rds_engine_version.pg.version
  database_name      = "klift"
  master_username    = "klift_admin"
  # RDS generates the password and keeps it in a Secrets Manager secret it rotates itself.
  # It never enters Terraform state or a Lambda environment (ADR 0007).
  manage_master_user_password         = true
  db_subnet_group_name                = aws_db_subnet_group.db.name
  vpc_security_group_ids              = [aws_security_group.db.id]
  storage_encrypted                   = true
  iam_database_authentication_enabled = true
  backup_retention_period             = var.db_backup_retention_days # 1 on the Free plan (ADR 0012)
  preferred_backup_window             = "03:00-04:00"
  copy_tags_to_snapshot               = true
  deletion_protection                 = true
  skip_final_snapshot                 = false
  final_snapshot_identifier           = "${local.name}-final"

  serverlessv2_scaling_configuration {
    min_capacity             = 0
    max_capacity             = var.db_max_acu
    seconds_until_auto_pause = var.db_auto_pause_seconds
  }

  lifecycle {
    ignore_changes = [engine_version] # minor upgrades happen in the maintenance window
  }
}

resource "aws_rds_cluster_instance" "db" {
  identifier                 = "${local.name}-1"
  cluster_identifier         = aws_rds_cluster.db.id
  instance_class             = "db.serverless"
  engine                     = aws_rds_cluster.db.engine
  engine_version             = aws_rds_cluster.db.engine_version
  publicly_accessible        = false
  auto_minor_version_upgrade = true
}
