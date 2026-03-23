// static/js/dashboard.js

const { createApp, ref, computed, onMounted, watch, nextTick, onBeforeUnmount } = Vue;

createApp({
  delimiters: ['[[', ']]'],
  setup() {
    // =========================
    // 1. 基础状态
    // =========================
    const user = ref(JSON.parse(localStorage.getItem('user')) || {});
    const tab = ref('publish');
    const roleMap = {
      'super_admin': '超级管理员',
      'school_admin': '校级管理员',
      'college_admin': '院级管理员',
      'organizer': '活动发起人',
      'student': '学生'
    };
    // 表单数据
   const newAct = ref({
    organizer_id: user.value.id,
    level: 'college',
    apply_type: 'instant',
    allow_cancel: true // [新增] 默认允许
});
    const posterFile = ref(null);

    // 设置项数据
    const newCollegeName = ref('');
    const newCatName = ref('');
    const newClassName = ref(''); // [新增] 班级添加

    // 列表数据
    const pendingActs = ref([]);
    const allActs = ref([]);
    const allUsers = ref([]);

    // 基础配置数据
    const colleges = ref([]);
    const categories = ref([]);
    const classes = ref({}); // [修复] 这里改为对象，因为后端返回的是 {'id': ['classA'], ...}

    // =========================
    // 2. 筛选与分页
    // =========================
    const currentPage = ref(1);
    const totalPages = ref(1);
    const searchKeyword = ref(''); // 后台通用搜索
    const filterCollege = ref(''); // [新增] 学院筛选
    const filterClass = ref('');   // [新增] 班级筛选
    const selectedCollegeIdForClass = ref(''); // [新增] 班级管理选中的学院ID

    // =========================
    // 3. 弹窗状态管理
    // =========================
    // 编辑用户
    const editingUser = ref(null);
    let modalInstance = null;

    // 二维码
    const currentQrAct = ref(null);
    let qrModalInstance = null;

    // 报名管理
    const currentRegs = ref([]);
    const currentRegAct = ref(null);
    const regSearchKeyword = ref(''); // 报名表内部搜索
    let regModalInstance = null;

    // 统计
    const statsData = ref({ kpi: {}, chart_category: [], chart_checkin: [] });

    // 通用状态提示弹窗 (Success/Error)
    const statusModal = ref({ title: '', msg: '', type: 'success' });
    let statusModalInstance = null;

    // 通用确认弹窗 (Confirm)
    const confirmModalState = ref({ msg: '' });
    let confirmModalInstance = null;
    let pendingAction = null; // 暂存待执行函数

    // =========================
    // 4. 计算属性
    // =========================
    // 过滤报名名单 (支持搜姓名/学号)
    const filteredRegs = computed(() => {
      if (!regSearchKeyword.value) return currentRegs.value;
      const k = regSearchKeyword.value.toLowerCase();
      return currentRegs.value.filter(r =>
        (r.user_name && r.user_name.toLowerCase().includes(k)) ||
        (r.student_id && String(r.student_id).includes(k))
      );
    });
   const availableClassesForFilter = computed(() => {
      // 1. 如果没选学院，就不显示班级（或者你可以选择显示所有，但通常没选学院不显示班级）
      if (!filterCollege.value) {
        return [];
      }

      // 2. 在 colleges 数组里，找到名字和当前选中名字一样的那个对象
      const targetCol = colleges.value.find(c => c.name === filterCollege.value);

      // 3. 如果找到了对象（拿到了ID），就去 classes 字典里取数据
      if (targetCol) {
        return classes.value[targetCol.id] || [];
      }

      return [];
    });
    // [修复] 根据选中的学院ID，动态获取班级列表
    const currentCollegeClasses = computed(() => {
      if (!selectedCollegeIdForClass.value) return [];
      // 从 classes 对象中根据 ID 取值，如果没有则返回空数组
      return classes.value[selectedCollegeIdForClass.value] || [];
    });

    // =========================
    // 5. 工具函数
    // =========================

    // 显示状态提示 (替代 alert)
    const showStatus = (msg, type = 'success', title = '') => {
      if (!title) title = type === 'success' ? '操作成功' : '提示';
      statusModal.value = { title, msg, type };
      const el = document.getElementById('statusModal');
      if (el) {
        statusModalInstance = new bootstrap.Modal(el);
        statusModalInstance.show();
      } else {
        alert(msg); // 降级
      }
    };

    // 显示确认框 (替代 confirm)
    const showConfirm = (msg, action) => {
      confirmModalState.value.msg = msg;
      pendingAction = action;
      const el = document.getElementById('confirmModal');
      if (el) {
        confirmModalInstance = new bootstrap.Modal(el);
        confirmModalInstance.show();
      } else {
        // 降级处理
        if (confirm(msg)) action();
      }
    };

    // 执行确认操作
    const executeConfirm = async () => {
      if (pendingAction) {
        if (confirmModalInstance) confirmModalInstance.hide();
        await pendingAction();
        pendingAction = null;
      }
    };

    // 修复侧边栏布局
    const ensureSidebarLayout = async () => {
      await nextTick();
      const sidebar = document.querySelector('.sidebar');
      if (sidebar) {
        sidebar.style.height = '100vh';
        sidebar.style.overflowY = 'auto';
        if (sidebar.parentElement && sidebar.parentElement !== document.body) {
          sidebar.parentElement.classList.add('dashboard-layout');
        }
        if (sidebar.nextElementSibling) {
          sidebar.nextElementSibling.classList.add('main');
        }
      }
    };
    const handleResize = () => ensureSidebarLayout();

    // =========================
    // 6. API 定义
    // =========================
    const api = {
      // 活动
      publish: (formData) =>
        axios.post('/api/activities', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        }),
      audit: (id, s) => axios.post('/api/activity/approve', { id, status: s }),
      deleteAct: (id) => axios.delete(`/api/activities/${id}`),

      // 报名管理
      getRegs: (actId) => axios.get(`/api/activity/registrations?activity_id=${actId}`),
      auditReg: (regId, action) => axios.post('/api/registration/audit', { reg_id: regId, action: action }),

      // 用户
      updateUser: (id, d) => axios.put(`/api/users/${id}`, d),
      deleteUser: (id) => axios.delete(`/api/users/${id}`),

      // 设置 [修复：增加 collegeId 参数支持]
      getSettings: () => axios.get('/api/settings/data'),
      manageItem: (type, method, name, collegeId = null) =>
        axios({
          method,
          url: `/api/settings/${type}`,
          // 如果是 POST 放在 data，DELETE 放在 params，并将 college_id 加入
          [method === 'POST' ? 'data' : 'params']: {
            name: name,
            college_id: collegeId
          }
        }),

      // 统计
      getStats: () => axios.get('/api/stats')
    };

    // =========================
    // 7. 核心业务逻辑
    // =========================

    // 加载数据 (核心)
    const loadData = async () => {
      await ensureSidebarLayout();

      // 加载基础配置 (学院/分类/班级)
      const settingRes = await api.getSettings();
      const settingData = settingRes.data?.data || {};
      colleges.value = settingData.colleges || [];
      categories.value = settingData.categories || [];
      // [修复] 正确读取后端返回的班级字典
      classes.value = settingData.classes_by_college || {};

      // 构造查询参数
      const params = {
        requester_id: user.value.id,
        page: currentPage.value,
        per_page: 10,
        keyword: searchKeyword.value,
        filter_college: filterCollege.value, // [新增]
        filter_class: filterClass.value      // [新增]
      };

      // 1. 待审核列表
      if (tab.value === 'approve') {
        params.status = 0;
        const res = await axios.get('/api/activities', { params });
        const data = res.data?.data || {};
        pendingActs.value = data.items || [];
        totalPages.value = data.total_pages || 1;
      }

      // 2. 活动管理列表
      if (tab.value === 'list') {
        if ('status' in params) delete params.status; // 查全部状态
        const res = await axios.get('/api/activities', { params });
        const data = res.data?.data || {};
        allActs.value = data.items || [];
        totalPages.value = data.total_pages || 1;
      }

      // 3. 用户列表
      if (tab.value === 'users') {
        const res = await axios.get('/api/users', { params });
        const data = res.data?.data || {};
        allUsers.value = data.items || [];
        totalPages.value = data.total_pages || 1;
      }

      // 4. 统计 (不分页)
      if (tab.value === 'stats') {
        const res = await api.getStats();
        statsData.value = res.data?.data || statsData.value;
        // 渲染图表
        setTimeout(() => {
          const elBar = document.getElementById('chartCategory');
          if (elBar) {
            const chartBar = echarts.init(elBar);
            chartBar.setOption({
              tooltip: { trigger: 'axis' },
              grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
              xAxis: { type: 'category', data: (res.data?.data?.chart_category || []).map(i => i.name) },
              yAxis: { type: 'value' },
              series: [{
                data: (res.data?.data?.chart_category || []).map(i => i.value),
                type: 'bar',
                itemStyle: { color: '#4f46e5' }
              }]
            });
          }
          const elPie = document.getElementById('chartPie');
          if (elPie) {
            const chartPie = echarts.init(elPie);
            chartPie.setOption({
              tooltip: { trigger: 'item' },
              legend: { bottom: '0%' },
              series: [{
                name: '签到',
                type: 'pie',
                radius: ['40%', '70%'],
                data: res.data?.data?.chart_checkin || []
              }]
            });
          }
        }, 100);
      }
    };

    // 发布活动
    const handleFileUpload = (e) => {
      posterFile.value = e.target.files?.[0];
    };

    const publish = async () => {
      if (!newAct.value.title) return showStatus('标题必填', 'error');

      const fd = new FormData();
      fd.append('organizer_id', user.value.id);
      for (let k in newAct.value) {
        if (k !== 'organizer_id' && newAct.value[k]) fd.append(k, newAct.value[k]);
      }
      if (posterFile.value) fd.append('poster', posterFile.value);

      try {
        await api.publish(fd);
        showStatus('提交成功，请等待审核');
        // 重置表单
        newAct.value = { organizer_id: user.value.id, level: 'college', apply_type: 'instant' };
        posterFile.value = null;
        const inputEl = document.getElementById('posterInput');
        if (inputEl) inputEl.value = '';
        await loadData();
      } catch (e) {
        showStatus(e.response?.data?.msg || '提交失败', 'error');
      }
    };

    // 报名管理 & 签到
    const openRegManager = async (act) => {
      try {
        currentRegAct.value = act;
        regSearchKeyword.value = ''; // 重置内部搜索
        const res = await api.getRegs(act.id);
        currentRegs.value = res.data?.data || [];
        regModalInstance = new bootstrap.Modal(document.getElementById('regManagerModal'));
        regModalInstance.show();
      } catch (e) {
        showStatus('获取报名列表失败', 'error');
      }
    };

    const auditReg = async (regId, action) => {
      try {
        await api.auditReg(regId, action);
        const target = currentRegs.value.find(r => r.id === regId);
        if (target) target.status = action === 'approve' ? 'approved' : 'rejected';
      } catch (e) {
        showStatus('操作失败', 'error');
      }
    };

    const manualCheckin = (r) => {
      if (r.status !== 'approved') return showStatus('未录取不能签到', 'error');
      if (r.has_checked_in) return;

      showConfirm(`确定给【${r.user_name}】手动签到吗？`, async () => {
        try {
          await axios.post('/api/checkin/manual', {
            requester_id: user.value.id,
            reg_id: r.id
          });
          showStatus('签到成功');
          r.has_checked_in = true;
        } catch (e) {
          showStatus(e.response?.data?.msg || '签到失败', 'error');
        }
      });
    };

    // 审核活动 (通过/驳回)
    const audit = async (id, s) => {
      try {
        await axios.post('/api/activity/approve', {
          id,
          status: s,
          requester_id: user.value.id
        });
        showStatus(s === 1 ? '已通过' : '已驳回');
        pendingActs.value = pendingActs.value.filter(a => a.id !== id);
        await loadData();
      } catch (e) {
        showStatus('操作失败', 'error');
      }
    };

    // 删除活动
    const deleteActivity = (id) => {
      showConfirm('确定要永久删除这个活动吗？', async () => {
        try {
          await api.deleteAct(id);
          showStatus('删除成功');
          await loadData();
        } catch (e) {
          showStatus('删除失败', 'error');
        }
      });
    };

    // 显示二维码
    const showQrCode = (act) => {
      currentQrAct.value = act;
      qrModalInstance = new bootstrap.Modal(document.getElementById('qrModal'));
      qrModalInstance.show();
    };

    // 基础设置管理 (添加/删除 学院/分类/班级)
    const addItem = async (t, n) => {
      const v = (n || '').trim();
      if (!v) {
        showStatus('名称不能为空', 'error');
        return;
      }

      // [修复] 对于班级添加，检查是否选择了学院
      if (t === 'class' && !selectedCollegeIdForClass.value) {
        showStatus('请先选择一个学院', 'error');
        return;
      }

      try {
        // [修复] 发请求时携带 college_id
        await api.manageItem(t, 'POST', v, selectedCollegeIdForClass.value);

        // 清空对应输入框
        if (t === 'college') newCollegeName.value = '';
        else if (t === 'class') newClassName.value = '';
        else newCatName.value = '';

        showStatus('添加成功');
        await loadData();   // 重新拉一次列表
      } catch (e) {
        console.error('addItem error:', e);
        showStatus(e.response?.data?.msg || '添加失败', 'error');
      }
    };


    const delItem = (t, n) => {
      showConfirm(`确定删除 "${n}" 吗？`, async () => {
        try {
          // [修复] 删除班级时也需要携带 college_id
          await api.manageItem(t, 'DELETE', n, selectedCollegeIdForClass.value);
          showStatus('删除成功');
          await loadData();
        } catch (e) {
          showStatus('删除失败', 'error');
        }
      });
    };

    // 用户权限管理
    const openEditUser = (u) => {
      editingUser.value = { ...u };
      modalInstance = new bootstrap.Modal(document.getElementById('editUserModal'));
      modalInstance.show();
    };

    const saveUserChanges = async () => {
      try {
        await api.updateUser(editingUser.value.id, {
          ...editingUser.value,
          requester_id: user.value.id
        });
        modalInstance.hide();
        showStatus('修改成功');
        await loadData();
      } catch (e) {
        showStatus('保存失败', 'error');
      }
    };

    const deleteUser = (id) => {
      showConfirm('确定要删除该用户吗？', async () => {
        try {
          await api.deleteUser(id);
          showStatus('删除成功');
          await loadData();
        } catch (e) {
          showStatus('操作失败', 'error');
        }
      });
    };

    // 分页 & 搜索控制
    const changePage = (p) => {
      if (p >= 1 && p <= totalPages.value) {
        currentPage.value = p;
        loadData();
      }
    };

    const doSearch = () => {
      currentPage.value = 1;
      loadData();
    };

    // 重置筛选
    const resetFilters = () => {
      searchKeyword.value = '';
      filterCollege.value = '';
      filterClass.value = '';
      currentPage.value = 1;
      loadData();
    };

    // 监听筛选器变化 -> 自动刷新
    watch([filterCollege, filterClass], () => {
      currentPage.value = 1;
      loadData();
    });

    // 监听 Tab 变化 -> 重置状态
    watch(tab, async () => {
      currentPage.value = 1;
      searchKeyword.value = '';
      filterCollege.value = '';
      filterClass.value = '';
      totalPages.value = 1;
      await ensureSidebarLayout();
      await loadData();
    });

    // 生命周期
    onMounted(async () => {
      if (!user.value.id) location.href = '/login';
      window.addEventListener('resize', handleResize);
      await loadData();
    });

    onBeforeUnmount(() => {
      window.removeEventListener('resize', handleResize);
    });

    return {
      user, tab, newAct, posterFile,
      pendingActs, allActs, allUsers,
      colleges, categories, classes,
      newCollegeName, newCatName, newClassName,

      // [修复] 导出班级管理相关的变量
      selectedCollegeIdForClass,
      currentCollegeClasses,

      // 弹窗状态
      statusModal, showStatus,
      confirmModalState, executeConfirm,
      currentQrAct, editingUser,

      // 报名管理
      currentRegAct, currentRegs, regSearchKeyword, filteredRegs,
      openRegManager, auditReg, manualCheckin,

      // 筛选/分页/搜索
      currentPage, totalPages, searchKeyword,
      filterCollege, filterClass,
      changePage, doSearch, resetFilters,
availableClassesForFilter, roleMap,
      // 方法
      handleFileUpload, publish, audit, deleteActivity, showQrCode,
      addItem, delItem, openEditUser, saveUserChanges, deleteUser,
      statsData, loadData
    };
  }
}).mount('#app');
