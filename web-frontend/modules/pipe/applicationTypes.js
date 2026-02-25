import { ApplicationType } from '@baserow/modules/core/applicationTypes'
import SidebarComponentPipe from '@baserow/modules/pipe/components/sidebar/SidebarComponentPipe'

export class PipeApplicationType extends ApplicationType {
  static getType() {
    return 'pipe'
  }

  getIconClass() {
    return 'iconoir-git-fork'
  }

  getName() {
    const { $i18n: i18n } = this.app
    return i18n.t('applicationType.pipe')
  }

  getDefaultName() {
    const { $i18n: i18n } = this.app
    return i18n.t('applicationType.pipeDefaultName')
  }

  getSidebarComponent() {
    return SidebarComponentPipe
  }

  supportsTrash() {
    return true
  }

  getOrder() {
    return 30
  }
}
