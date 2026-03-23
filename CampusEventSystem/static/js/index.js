const { createApp, ref, onMounted, computed, nextTick } = Vue;

createApp({
  delimiters: ['[[', ']]'],
  setup() {
    const user = ref(JSON.parse(localStorage.getItem('user')));
    const currentTab = ref('hall');

    // 数据
    const activities = ref([]);
    const myRegs = ref([]);
    const hotActivities = ref([]);
    const categories = ref([]);

    // 筛选
    const keyword = ref('');
    const selectedCat = ref('');
    // const manualCheckinId = ref('');
    const sortOrder = ref('new');

    // 详情弹窗
    const currentAct = ref(null);
    const comments = ref([]);
    const newComment = ref({ rating: 5, content: '' });
    let detailModalInstance = null;

    // 报名文件（用于 apply_type=file）
    const applyFile = ref(null);

    const handleApplyFileUpload = (e) => {
      const f = e.target.files?.[0];
      applyFile.value = f || null;
    };

    // 扫码
    let html5QrcodeScanner = null;
    let scanModalInstance = null;

    // 计算
    const todayCount = computed(() => activities.value.length);

    const sortedActivities = computed(() => {
      const arr = [...activities.value];
      if (sortOrder.value === 'hot') {
        return arr.sort((a, b) => (b.reg_count || 0) - (a.reg_count || 0));
      }
      // new：后端一般已按 created_at desc 排了，这里保持即可
      return arr;
    });

    const todoList = computed(() => myRegs.value.filter(r => !r.has_checked_in));
    const doneList = computed(() => myRegs.value.filter(r => r.has_checked_in));
    const stats = computed(() => ({
      total: myRegs.value.length,
      todo: todoList.value.length,
      done: doneList.value.length
    }));

    // -----------------------------
    // API
    // -----------------------------
    const fetchSettings = async () => {
      try {
        const res = await axios.get('/api/settings/data');
        const data = res.data?.data || {};
        categories.value = data.categories || [];
      } catch (e) {
        categories.value = [];
      }
    };

const page = ref(1);
const totalPages = ref(1);

// 修改 fetchActivities 方法
const fetchActivities = async () => {
    try {
        const res = await axios.get(`/api/activities`, {
            params: {
                status: 1,
                keyword: keyword.value,
                category: selectedCat.value,
                page: page.value,  // 传页码
                per_page: 6       // 前台每页9个
            }
        });
        const data = res.data?.data || {};
        if (data.items) {
            activities.value = data.items;
            totalPages.value = data.total_pages || 1;
        } else {
            activities.value = data || [];
        }
    } catch (e) { console.error(e); }
};

    const selectCat = (c) => {
      selectedCat.value = c;
      fetchActivities();
    };
const changePage = (p) => {
    if (p < 1 || p > totalPages.value) return;
    page.value = p;
    fetchActivities();
    // 滚回顶部
    document.getElementById('main-content')?.scrollIntoView({ behavior: 'smooth' });
};
    const resetFilter = () => {
      keyword.value = '';
      selectedCat.value = '';
      sortOrder.value = 'new';
      page.value = 1;
      fetchActivities();
    };

    const fetchMyRegs = async () => {
      currentTab.value = 'profile';
      if (!user.value) return;
      const res = await axios.get(`/api/my_registrations?user_id=${user.value.id}`);
      myRegs.value = res.data?.data || [];
    };
const cancelReg = async (reg) => {
  if (!confirm(`确定要取消活动“${reg.activity_title}”的报名吗？`)) return;

  try {
    const res = await axios.post('/api/cancel_registration', {
      user_id: user.value.id,
      activity_id: reg.activity_id
    });
    alert(res.data?.msg);
    // 刷新列表
    await fetchMyRegs();
    // 顺便刷新一下热度和活动列表，因为名额释放了
    fetchActivities();
  } catch (e) {
    alert(e.response?.data?.msg || '取消失败');
  }
};
    const fetchHot = async () => {
      try {
        const res = await axios.get('/api/activities/hot');
        hotActivities.value = res.data?.data || [];
      } catch (e) {
        hotActivities.value = [];
      }
    };

    // -----------------------------
    // 详情弹窗
    // -----------------------------
    const openDetail = async (act) => {
      // act 可能是 id，做一次兜底
      let realAct = act;
      if (typeof act === 'number' || typeof act === 'string') {
        const id = Number(act);
        realAct = activities.value.find(a => a.id === id) || hotActivities.value.find(a => a.id === id) || null;
      }
      if (!realAct) return alert('活动不存在');

      currentAct.value = realAct;

      // 打开时清空文件（避免上一次残留）
      applyFile.value = null;

      const res = await axios.get(`/api/comments?activity_id=${realAct.id}`);
      comments.value = res.data?.data || [];
      newComment.value = { rating: 5, content: '' };

      detailModalInstance = new bootstrap.Modal(document.getElementById('detailModal'));
      detailModalInstance.show();
    };

    const submitComment = async () => {
      if (!user.value) return alert('先登录');
      if (!newComment.value.content) return;

      await axios.post('/api/comment', {
        user_id: user.value.id,
        activity_id: currentAct.value.id,
        ...newComment.value
      });

      const res = await axios.get(`/api/comments?activity_id=${currentAct.value.id}`);
      comments.value = res.data?.data || [];
      newComment.value.content = '';
    };

    // -----------------------------
    // ✅ 报名（兼容首页/详情）
    // -----------------------------
    const register = async (actOrId) => {
      if (!user.value) return alert('请先登录');

      // 兼容：首页可能传 act.id
      let act = actOrId;
      if (typeof actOrId === 'number' || typeof actOrId === 'string') {
        const id = Number(actOrId);
        act = activities.value.find(a => a.id === id) || hotActivities.value.find(a => a.id === id) || null;
      }
      if (!act || !act.id) return alert('活动信息获取失败，请点击详情后报名');

      // 结束/不可报名
      if (act.status !== 1) return alert('活动已结束或不可报名');

      // ✅ 如果是 approval/file：首页没有上传控件 => 直接弹出详情报名
      if (act.apply_type === 'approval' || act.apply_type === 'file') {
        // 如果当前没打开详情，就打开
        if (!currentAct.value || currentAct.value.id !== act.id) {
          await openDetail(act);
        }
        // 在详情里再点一次“立即报名/提交材料并报名”
        return;
      }

      // instant：直接报名
      const fd = new FormData();
      fd.append('user_id', user.value.id);
      fd.append('activity_id', act.id);

      try {
        const res = await axios.post('/api/register_activity', fd, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        alert(res.data?.msg || '报名成功');

        if (currentTab.value === 'profile') await fetchMyRegs();
        await fetchHot();
      } catch (e) {
        alert(e.response?.data?.msg || '报名失败');
      }
    };

    // ✅ 专门给“详情弹窗”按钮用：支持 file 上传 / approval 申请
    const registerFromDetail = async () => {
      if (!user.value) return alert('请先登录');
      const act = currentAct.value;
      if (!act?.id) return;

      if (act.status !== 1) return alert('活动已结束或不可报名');

      // file：必须有文件
      if (act.apply_type === 'file' && !applyFile.value) {
        return alert('该活动需要上传报名材料，请先选择文件');
      }

      const fd = new FormData();
      fd.append('user_id', user.value.id);
      fd.append('activity_id', act.id);
      if (act.apply_type === 'file' && applyFile.value) {
        fd.append('apply_file', applyFile.value);
      }

      try {
        const res = await axios.post('/api/register_activity', fd, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });
        alert(res.data?.msg || '操作成功');

        // 刷新
        if (currentTab.value === 'profile') await fetchMyRegs();
        await fetchHot();

        // 关闭弹窗
        try { detailModalInstance?.hide(); } catch (e) {}
        applyFile.value = null;
      } catch (e) {
        alert(e.response?.data?.msg || '报名失败');
      }
    };

    // -----------------------------
    // 签到
    // -----------------------------
    // const manualCheckIn = () => {
    //   if (manualCheckinId.value) doCheckIn(parseInt(manualCheckinId.value));
    // };

const doCheckIn = async (checkinCode) => {
  if (!user.value) return alert('先登录');
  try {
    const res = await axios.post('/api/checkin', {
      user_id: user.value.id,
      checkin_code: checkinCode   // ✅ 只传扫码文本
    });
    alert(res.data?.msg || '签到成功');
    if (currentTab.value === 'profile') await fetchMyRegs();
  } catch (e) {
    alert(e.response?.data?.msg || '签到失败');
  }
};


    const focusManualInput = async () => {
      currentTab.value = 'hall';
      await nextTick();
      document.getElementById('manualInput')?.focus();
      document.getElementById('main-content')?.scrollIntoView({ behavior: 'smooth' });
    };

    // -----------------------------
    // 扫码
    // -----------------------------
    const startScanner = () => {
      if (!user.value) return alert("请先登录");
      scanModalInstance = new bootstrap.Modal(document.getElementById('scanModal'));
      scanModalInstance.show();

      setTimeout(() => {
        try {
          html5QrcodeScanner = new Html5QrcodeScanner(
            "reader",
            { fps: 10, qrbox: { width: 250, height: 250 } },
            false
          );
          html5QrcodeScanner.render(onScanSuccess, () => {});
        } catch (e) {
          console.error(e);
          alert("无法启动摄像头");
        }
      }, 500);
    };

 const onScanSuccess = async (text) => {
  await stopScanner();
  if (!text || !text.startsWith("CHECKIN:")) return alert("无效二维码，请扫描 CHECKIN:token");
  await doCheckIn(text); // ✅ 直接传完整签到码
};


    const stopScanner = async () => {
      try { if (html5QrcodeScanner) await html5QrcodeScanner.clear(); } catch (e) {}
      try { if (scanModalInstance) scanModalInstance.hide(); } catch (e) {}
    };

    // -----------------------------
    // 工具
    // -----------------------------
    const scrollToContent = () => document.getElementById('main-content')?.scrollIntoView({ behavior: 'smooth' });
    const logout = () => { localStorage.clear(); location.href = '/login'; };

    onMounted(() => {
      if (!user.value) location.href = '/login';
      fetchSettings();
      fetchActivities();
      fetchHot();
    });

    return {
      user, currentTab,
      activities, myRegs, hotActivities, categories,
      keyword, selectedCat, sortOrder,

      currentAct, comments, newComment,
      todoList, doneList, stats,
      sortedActivities, todayCount,

      fetchActivities, selectCat, resetFilter,
      fetchMyRegs,

      // ✅ 报名相关
      register,
      registerFromDetail,
      handleApplyFileUpload,
      applyFile,
 cancelReg,
         page,
         totalPages,
         changePage,
        doCheckIn, focusManualInput,
      openDetail, submitComment,
      startScanner, stopScanner,
      scrollToContent, logout
    };
  }
}).mount('#app');
