import { ApplicationType } from '@baserow/modules/core/applicationTypes'
import SidebarComponentPipe from '@baserow/modules/pipe/components/sidebar/SidebarComponentPipe'
import ApplicationContext from '@baserow/modules/pipe/components/application/ApplicationContext'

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

  getNamePlural() {
    const { $i18n: i18n } = this.app
    return i18n.t('applicationType.pipes')
  }

  getDefaultName() {
    const { $i18n: i18n } = this.app
    return i18n.t('applicationType.pipeDefaultName')
  }

  getApplicationContextComponent() {
    return ApplicationContext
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

  /**
   * Navigate to the kanban board view when a pipe application is selected
   * from the sidebar.
   */
  select(application, { $router }) {
    $router.push({ name: 'pipe-board', params: { pipeId: application.id } })
  }
}
