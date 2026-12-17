# IDT&S Container Working Group (CWG) images

The various projects under https://git.web.boeing.com/container/images will provide [IDT&S CWG](https://container.pages.boeing.com/) images using a new build process. 

Various information regarding the images such as strategy, suitability, etc is available on the [image information](image-information.md) page.

The set of images previously provided at https://git.web.boeing.com/container/boeing-images is no longer being maintained.

## Images provided

### Base Images

| Image                                                                           | Description                                                        |
|---------------------------------------------------------------------------------|--------------------------------------------------------------------|
| [ubi10-minimal](https://git.web.boeing.com/container/images/base/ubi10-minimal) | This is the main common base image based on Red Hat UBI 10 minimal |
| [ubi10](https://git.web.boeing.com/container/images/base/ubi10)                 | This is the main common base image based on Red Hat UBI 10         |
| [ubi10-micro](https://git.web.boeing.com/container/images/base/ubi10-micro)     | This is the main common base image based on Red Hat UBI 10 micro   |
| [ubi9-minimal](https://git.web.boeing.com/container/images/base/ubi9-minimal)   | This is the main common base image based on Red Hat UBI 9 minimal  |
| [ubi9](https://git.web.boeing.com/container/images/base/ubi9)                   | This is the main common base image based on Red Hat UBI 9          |
| [ubi9-micro](https://git.web.boeing.com/container/images/base/ubi9-micro)       | This is the main common base image based on Red Hat UBI 9 micro    |
| [ubuntu22](https://git.web.boeing.com/container/images/base/ubuntu22)           | This is the main common base image based on Ubuntu 22              |
| [ubuntu24](https://git.web.boeing.com/container/images/base/ubuntu24)           | This is the main common base image based on Ubuntu 24              |

### Stack Images

| Image                                                                                                | Description                                                           |
|------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------|
| [.Net 6](https://git.web.boeing.com/container/images/stack/ubi9minimal-dotnet6)                      | Stack image providing .NET v6.x                                       |
| [.Net 7](https://git.web.boeing.com/container/images/stack/ubi9minimal-dotnet7)                      | Stack image providing .NET v7.x                                       |
| [.Net 8](https://git.web.boeing.com/container/images/stack/ubi9minimal-dotnet8)                      | Stack image providing .NET v8.x                                       |
| [.Net 9](https://git.web.boeing.com/container/images/stack/ubi10minimal-dotnet9)                     | Stack image providing .NET v9.x using UBI10 base image                |
| [.Net 9](https://git.web.boeing.com/container/images/stack/ubi9minimal-dotnet9)                      | Stack image providing .NET v9.x using UBI9 base image                 |
| [.Net 10](https://git.web.boeing.com/container/images/stack/ubi10minimal-dotnet10)                   | Stack image providing .NET v10.x                                      |
| [CPP11](https://git.web.boeing.com/container/images/stack/ubi9minimal-cpp11)                         | Stack image providing C/C++ toolchain using GCC v11.x                 |
| [Go1](https://git.web.boeing.com/container/images/stack/ubi9minimal-go1)                             | Stack image providing Go v1.x                                         |
| [JDK11](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk11)                         | Stack image providing JDK 11                                          |
| [JDK11-Maven3](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk11-maven3)           | Stack image providing JDK 11 + Maven v3.x                             |
| [JDK11-Tomcat9](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk11-tomcat9)         | Stack image providing JDK 11 + Tomcat v9.x                            |
| [JDK17](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk17)                         | Stack image providing JDK 17                                          |
| [JDK17-Maven3](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk17-maven3)           | Stack image providing JDK 17 + Maven v3.x                             |
| [JDK17-Tomcat10](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk17-tomcat10)       | Stack image providing JDK 17 + Tomcat v10.x                           |
| [JDK21](https://git.web.boeing.com/container/images/stack/ubi10minimal-jdk21)                        | Stack image providing JDK 21 using UBI10 base image                   |
| [JDK21-rt](https://git.web.boeing.com/container/images/stack/ubi10minimal-jdk21-rt)                  | Stack image providing JDK 21 runtime                                  |
| [JDK21](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk21)                         | Stack image providing JDK 21 using UBI9 base image                    |
| [JDK21-Maven3](https://git.web.boeing.com/container/images/stack/ubi9minimal-jdk21-maven3)           | Stack image providing JDK 21 + Maven v3.x                             |
| [JDK21-Tomcat11](https://git.web.boeing.com/container/images/stack/ubi10minimal-jdk21-tomcat11)      | Stack image providing JDK 21 + Tomcat v11.x                           |
| [JDK25](https://git.web.boeing.com/container/images/stack/ubi10minimal-jdk25)                        | Stack image providing JDK 25                                          |
| [JDK25-rt](https://git.web.boeing.com/container/images/stack/ubi10minimal-jdk25-rt)                  | Stack image providing JDK 25 runtime                                  |
| [JDK25-Maven3](https://git.web.boeing.com/container/images/stack/ubi10minimal-jdk25-maven3)          | Stack image providing JDK 25 + Maven v3.x                             |
| [NodeJS18](https://git.web.boeing.com/container/images/stack/ubi9minimal-node18)                     | Stack image providing NodeJS v18.x                                    |
| [NodeJS18-Python311](https://git.web.boeing.com/container/images/stack/ubi9minimal-node18-python311) | Stack image providing NodeJS v18.x + Python v3.11.x                   |
| [NodeJS20](https://git.web.boeing.com/container/images/stack/ubi9minimal-node20)                     | Stack image providing NodeJS v20.x                                    |
| [NodeJS22](https://git.web.boeing.com/container/images/stack/ubi9minimal-node22)                     | Stack image providing NodeJS v22.x                                    |
| [NodeJS24](https://git.web.boeing.com/container/images/stack/ubi10minimal-node24)                    | Stack image providing NodeJS v24.x                                    |
| [Python39](https://git.web.boeing.com/container/images/stack/ubi9minimal-python39)                   | Stack image providing Python v3.9.x                                   |
| [Python311](https://git.web.boeing.com/container/images/stack/ubi9minimal-python311)                 | Stack image providing Python v3.11.x                                  |
| [Python312](https://git.web.boeing.com/container/images/stack/ubi10minimal-python312)                | Stack image providing Python v3.12.x using UBI10 base image           |
| [Python312](https://git.web.boeing.com/container/images/stack/ubi9minimal-python312)                 | Stack image providing Python v3.12.x using UBI9 base image            |
| [Python313](https://git.web.boeing.com/container/images/stack/ubi10-python313)                       | Stack image providing Python v3.13.x                                  |
| [Rust1](https://git.web.boeing.com/container/images/stack/ubi9minimal-rust1)                         | Stack image providing upstream OSS Rust v1.x                          |

### Utility Images

| Image                                                                                     | Description                                                                               |
|-------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------|
| [angular](https://git.web.boeing.com/container/images/util/angular)                       | Utility image providing the Angular CLI                                                   |
| [bruno](https://git.web.boeing.com/container/images/util/bruno)                           | Utility image providing the `bruno` CLI for performing API testing                        |
| [cf](https://git.web.boeing.com/container/images/util/cf)                                 | Utility image providing the TAS `cf` CLI                                                  |
| [codex](https://git.web.boeing.com/container/images/util/codex)                           | Utility image providing OpenAI `codex` CLI                                                |
| [coverity](https://git.web.boeing.com/container/images/util/coverity)                     | Utility image providing Coverity                                                          |
| [coverity-ubi9](https://git.web.boeing.com/container/images/util/coverity-ubi9)           | Utility image providing Coverity for legacy technologies                                  |
| [cypress](https://git.web.boeing.com/container/images/util/cypress)                       | Utility image providing Cypress for end-to-end testing                                    |
| [docker-ce](https://git.web.boeing.com/container/images/util/docker-ce)                   | Utility image providing the Docker Engine Community Edition client                        |
| [docker-ce-dind](https://git.web.boeing.com/container/images/util/docker-ce-dind)         | Utility image providing the Docker Engine Community Edition server (for Docker-in-Docker) |
| [doxygen](https://git.web.boeing.com/container/images/util/doxygen)                       | Utility image providing the [doxygen](https://www.doxygen.nl/) tool                       |
| [gcloud](https://git.web.boeing.com/container/images/util/gcloud)                         | Utility image providing the GCP gcloud & kubectl CLI                                      |
| [git](https://git.web.boeing.com/container/images/util/git)                               | Utility image providing the git CLI                                                       |
| [gitlab-release-cli](https://git.web.boeing.com/container/images/util/gitlab-release-cli) | Utility image providing the GitLab Release CLI                                            |
| [glab](https://git.web.boeing.com/container/images/util/glab)                             | Utility image providing the GitLab CLI                                                    |
| [helm](https://git.web.boeing.com/container/images/util/helm)                             | Utility image providing the Kubernetes `helm` CLI                                         |
| [hugo](https://git.web.boeing.com/container/images/util/hugo)                             | Utility image providing the Hugo CLI                                                      |
| [hugo-node](https://git.web.boeing.com/container/images/util/hugo-node)                   | Utility image providing the Hugo CLI w/NodeJS                                             |
| [jf](https://git.web.boeing.com/container/images/util/jf)                                 | Utility image providing the JFrog `jf` CLI                                                |
| [kustomize](https://git.web.boeing.com/container/images/util/kustomize)                   | Utility image providing the Kubernetes `kustomize` CLI                                    |
| [matlab](https://git.web.boeing.com/container/images/util/matlab)                         | Utility image providing Matlab                                                            |
| [net-util](https://git.web.boeing.com/container/images/util/net-util)                     | Utility image providing various networking utilities for troubleshooting                  |
| [nginx](https://git.web.boeing.com/container/images/util/nginx)                           | Utility image providing the Nginx web server                                              |
| [ocp](https://git.web.boeing.com/container/images/util/ocp)                               | Utility image providing the OpenShift Container Platform tools (oc/kn/...)                |
| [rhc](https://git.web.boeing.com/container/images/util/rhc)                               | Utility image providing the Red Hat container toolchain (podman/buildah/skopeo)           |
| [s3cmd](https://git.web.boeing.com/container/images/util/s3cmd)                           | Utility image providing the s3cmd CLI for use with object storage                         |
| [sonarqube](https://git.web.boeing.com/container/images/util/sonarqube)                   | Utility image providing the SonarQube client for scanning NodeJS applications             |
| [ssh](https://git.web.boeing.com/container/images/util/ssh)                               | Utility image providing the ssh client for use to perform remote operations               |
| [twistcli](https://git.web.boeing.com/container/images/util/twistcli)                     | Utility image providing the Prisma Cloud/Twistlock container security scanning tool       |

## Build and publication process
For details around the process of building and publishing the images refer to https://git.web.boeing.com/container/images/common-pipeline.

## Usage in GitLab CI/CD pipelines

For an overview of the GitLab CI/CD pipeline stages that can be supported by using these images please see https://git.web.boeing.com/container/gitlabci/docs.

## Notifications

For information on how to get notified when new images become available please refer to the [notifications](notifications.md) page.

## Contributions

For information on how to request enhancements or provide contributions please refer to the [contributing](contributing.md) page.

# Image information

## Introduction

The container images provided are a deliverable of the Boeing IDT&S Container Working Group (CWG) which is an IPT consisting of Software Chapter, Architecture Chapter, Information Security, Infrastructure & Operations and interested users from across the enterprise.

The CWG images intend to provide:

1. A standard set of base images, including "full-sized" images for traditional use cases and size-optimized images for cloud-native use cases
2. "Stack" images that build upon the base images to additionally provide language run-times and libraries used by a number of commonly used programming language ecosystems
3. "Utility" image that can be used for special-purpose use cases and as building blocks of CI/CD pipelines

## Why are these images being provided

The container images provided via this project are intended to

1. Provide easily usable and vetted images that use enterprise standard technology products
2. Provide pre-configured access to other systems on the BEN

## Suitability

The container images provided via this project are suitable to implement Boeing internal systems, especially those provided by IDT&S assuming the provided support level is acceptable.

The container images provided via this project are not suitable for building products for delivery to customers. Programs that build & deliver products using container images should carefully consider their base image strategy.

## Strategy

The container images provided by this project historically were based on the RHEL ecosystem.

Currently, the strategy is to provide two sets of images:

1. Images based on the UBI ecosystem
2. Images based on the Ubuntu ecosystem

The UBI ecosystem is as described at https://www.redhat.com/en/blog/introducing-red-hat-universal-base-image as "designed to be a foundation for cloud-native and web application use cases developed in containers. All UBI content is a subset of RHEL". As such these images should be used if it's possible to follow the cloud-native strategy of continous updates to resolve issues. Please note that the component versions provided by these images are continously updated so it is normally not possible to setup processes to rebuild images based on old component versions. The "stack" and "utility" images are largely based on the UBI base images.

For use cases where it's not possible to follow the strategy of continously updating to the latest version to resolve issues and it's important to have reproducible builds based on old component versions it might be more suitable to use the Ubuntu images.

The main reasons why these two images ecosystems were selected to be used include:

1. They are produced by a known mainstream vendor that is commonly used in the industry
2. They are continuously updated to address security issues

## Approvals

The base images are based on enterprise standard technology products, see https://container.pages.boeing.com/standards_waivers/.

Some "stack" and "utility" images might contain additional technology products that require an approved waiver before use.

## Component management

The components (packages/libraries/run-times) included in the images are sourced from these primary sources in the following order:

1. Components included in the ecosystem provided by the base image (for example the JDK included in the UBI images is the distributions provided in the UBI repos)
2. OSS components are sourced from SRES (for example the PCF/TAS CLI utility image retrieves the CLI binary from SRES)
3. Boeing Product Managers (for example the Coverity utility image is created using binaries provided by the Coverity Product Managers)

The vast majority of components are provided by sources #1 and #2 as described above.

If Boeing Product Managers want to influence the choice of components provided as part of the images they can do so by filing an issue in the GitLab repository at https://git.web.boeing.com/container/boeing-images/-/issues or contacting the CWG directly.

## Image update frequency

The base images are updated based on the upstream release schedules. The "stack" and "utility" images are rebuilt when the base images change.

For UBI images the release schedule is every 6 weeks or more frequent if there is an important security finding that needs to be addressed.

For Ubuntu images the release schedule is approximately every 6-8 weeks.

## Image support level

The images are, as noted in ESATS, currently provided at Support Level of 'Level C - Low' as defined at https://collab3.web.boeing.com/sites/ESATS/ESATS%20User%20Guide/ESATS%20Vocabulary.aspx#SupportLevel. 

If images requiring a higher Support Level are required a different solution from what is provided by these images will have to be used.

# Image issues

## Image support

The primary support channel for the images is the Containers channel on Mattermost, https://mattermost.web.boeing.com/devhub/channels/containers.

## Bugs, feature requests...

To report bugs or to propose feature requests create a Work Item (Issue) in the GitLab project for the image.
# Notifications

When new images become available the following notifications are generated:

* An email is sent to `DL Container Image Notifications`. To be added to or removed from this DL please send an email to `DL Container Images`.
* An entry is added to the 'Container Image Notifications' channel on Mattermost at https://mattermost.web.boeing.com/devhub/channels/container-image-notifications by invoking a Mattermost incoming webhook
* # Ubuntu tar files for WSL

To make the Ubuntu images easily usable as Linux distros for use with WSL they are made available as tar files.

The process to convert new Ubuntu images to tar files is currently manual.

## Prerequisites

To follow the manual conversion process make sure to have the following programs installed (use devops-setup to install these on Windows):

* Docker Desktop
* S3 Browser

## Conversion process

1. Retrieve new Ubuntu image, for example `docker pull registry.web.boeing.com/container/images/base/ubuntu22:jammy-20260731.1-1`
2. In a Powershell window run the Ubuntu image, for example `docker run -it --rm --name jammy-20260731-1-1 registry.web.boeing.com/container/images/base/ubuntu22:jammy-20260731.1-1`
3. In a CMD window export the image to a tar file, for example `docker export jammy-20260731-1-1 > ubuntu22-jammy-20260731-1-1.tar`
4. Stop the image running in the powershell window
5. Upload the tar file to the CWG on-premises object storage account (ns0087.object1.cs.boeing.com:9021), for example to the `ubuntu22` bucket
6. Set the tar file to be publicly readable in the CWG object storage account bucket
7. Make a note of the URL to the newly available object

After the new set of Ubuntu tar files have all been uploaded to object storage, update the following file with the newly available URLs: https://git.web.boeing.com/software-chapter/forge/-/blob/main/content/posts/using-wsl.md?ref_type=heads
