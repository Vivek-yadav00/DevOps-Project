pipeline {
    agent any

    parameters {
        choice(
            name: 'ACTION',
            choices: ['apply', 'destroy'],
            description: 'Choose "apply" to provision and deploy, or "destroy" to tear down AWS infrastructure'
        )
        string(
            name: 'AWS_REGION',
            defaultValue: 'us-east-1',
            description: 'AWS region for Terraform deployment'
        )
    }

    environment {
        TF_IN_AUTOMATION = 'true'
        AWS_DEFAULT_REGION = "${params.AWS_REGION}"
        TF_VAR_aws_region = "${params.AWS_REGION}"
    }

    stages {
        stage('Checkout Source') {
            steps {
                checkout scm
            }
        }

        stage('Terraform Init & Validate') {
            steps {
                dir('terraform') {
                    sh 'terraform init'
                    sh 'terraform fmt -check'
                    sh 'terraform validate'
                }
            }
        }

        stage('Terraform Apply') {
            when {
                expression { params.ACTION == 'apply' }
            }
            steps {
                dir('terraform') {
                    sh 'terraform plan -out=tfplan'
                    sh 'terraform apply -auto-approve tfplan'
                    sh 'chmod 400 keys/*.pem'
                }
            }
        }

        stage('Wait for EC2 SSH') {
            when {
                expression { params.ACTION == 'apply' }
            }
            steps {
                sh 'python3 scripts/deploy.py --wait-ssh-only'
            }
        }

        stage('Ansible Configure & Deploy') {
            when {
                expression { params.ACTION == 'apply' }
            }
            steps {
                dir('ansible') {
                    sh 'ANSIBLE_CONFIG=./ansible.cfg ansible-playbook -i inventory.ini site.yml'
                }
            }
        }

        stage('Verify Health & Load Balancing') {
            when {
                expression { params.ACTION == 'apply' }
            }
            steps {
                sh 'python3 scripts/health_check.py'
            }
        }

        stage('Terraform Destroy') {
            when {
                expression { params.ACTION == 'destroy' }
            }
            steps {
                dir('terraform') {
                    sh 'terraform destroy -auto-approve'
                }
            }
        }
    }

    post {
        success {
            script {
                if (params.ACTION == 'apply') {
                    def appUrl = sh(script: 'terraform -chdir=terraform output -raw application_url', returnStdout: true).trim()
                    def nagiosUrl = sh(script: 'terraform -chdir=terraform output -raw nagios_dashboard_url', returnStdout: true).trim()
                    echo "========================================================="
                    echo "DEPLOYMENT SUCCEEDED!"
                    echo "Web Application URL : ${appUrl}"
                    echo "Nagios4 Dashboard   : ${nagiosUrl}"
                    echo "Nagios Login        : nagiosadmin / NagiosAdmin@123"
                    echo "========================================================="
                } else {
                    echo "AWS infrastructure destroyed cleanly."
                }
            }
        }
        failure {
            echo "Pipeline failed. Check console output above for Terraform/Ansible details."
        }
    }
}
